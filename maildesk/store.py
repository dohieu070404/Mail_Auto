"""Một kết nối cho mỗi luồng. Mọi thay đổi đều giữ khóa ghi từ trước khi đọc."""
from contextlib import contextmanager
import os
from pathlib import Path
import sqlite3
from uuid import uuid4

from . import vault
from .domain import (DONE, DRAFT, FAILED, PENDING, STATES, Duplicate, clean_name,
                     fold, gmail_address, suggest, utcnow)

VERSION = 2
LEGACY = {"id", "address", "canonical", "state", "created_at", "updated_at", "confirmed_at"}
# Chỉ lấy cờ có mật khẩu cho bảng, tìm kiếm và báo cáo.
FIELDS = """id, name, name_key, proposed, proposed_key, actual, actual_key, state,
            created_at, updated_at, confirmed_at, archived, password_dpapi IS NOT NULL AS has_password,
            coalesce(actual, proposed, '') AS address,
            coalesce(actual_key, proposed_key, '') AS canonical"""
ADD_PASSWORD = "ALTER TABLE accounts ADD COLUMN password_dpapi BLOB"
SCHEMA = (
    """CREATE TABLE accounts (
        id INTEGER PRIMARY KEY,
        name TEXT NOT NULL DEFAULT '', name_key TEXT NOT NULL DEFAULT '',
        proposed TEXT, proposed_key TEXT UNIQUE,
        actual TEXT, actual_key TEXT UNIQUE,
        state TEXT NOT NULL CHECK(state IN ('Dự kiến','Chờ xác minh','Đã xác nhận','Chưa thành công')),
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL, confirmed_at TEXT,
        archived INTEGER NOT NULL DEFAULT 0 CHECK(archived IN (0,1)),
        CHECK ((proposed IS NULL) = (proposed_key IS NULL)),
        CHECK ((actual IS NULL) = (actual_key IS NULL)),
        CHECK ((state='Đã xác nhận') = (confirmed_at IS NOT NULL)),
        CHECK ((state='Đã xác nhận') = (actual IS NOT NULL)))""",
    "CREATE INDEX by_state ON accounts(archived, state, id)",
    "CREATE INDEX by_list ON accounts(archived, id)",
    """CREATE TABLE history (
        seq INTEGER PRIMARY KEY, account_id INTEGER NOT NULL REFERENCES accounts(id),
        previous TEXT, state TEXT NOT NULL, changed_at TEXT NOT NULL, event TEXT NOT NULL)""",
    "CREATE INDEX by_account ON history(account_id, seq)",
    """CREATE TABLE session (
        id INTEGER PRIMARY KEY CHECK(id=1), query TEXT, state TEXT, archived INTEGER,
        selected INTEGER REFERENCES accounts(id))""",
)


def default_path():
    base = os.environ.get("LOCALAPPDATA")
    if not base:
        base = Path.home() / ("AppData/Local" if os.name == "nt" else ".local/share")
    return Path(base) / "MailDesk" / "accounts.sqlite3"


class Store:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(self.path, timeout=5, isolation_level=None)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys=ON")
        self.backup_path = None
        try:
            self._migrate()
        except BaseException:
            self.close()
            raise

    def close(self):
        self.db.close()

    @contextmanager
    def _write(self):
        self.db.execute("BEGIN IMMEDIATE")
        try:
            yield
            self.db.commit()
        except BaseException:
            self.db.rollback()
            raise

    def _backup(self):
        # Dùng kết nối đọc riêng để backup không bị kẹt trên khóa ghi của chính mình.
        target = self.path.with_name(f"accounts-before-v{VERSION}-{uuid4().hex[:10]}.sqlite3")
        reader = sqlite3.connect(self.path)
        try:
            backup = sqlite3.connect(target)
            try:
                reader.backup(backup)
                if backup.execute("PRAGMA quick_check").fetchone()[0] != "ok":
                    raise ValueError("Bản sao lưu không hợp lệ. Đã dừng nâng cấp.")
            finally:
                backup.close()
        except BaseException:
            target.unlink(missing_ok=True)
            raise
        finally:
            reader.close()
        self.backup_path = target

    def _migrate(self):
        if self.db.execute("PRAGMA user_version").fetchone()[0] == VERSION:
            return
        with self._write():
            version = self.db.execute("PRAGMA user_version").fetchone()[0]
            if version == VERSION:
                return
            if version == 1:
                self._backup()
                self.db.execute(ADD_PASSWORD)
                self.db.execute(f"PRAGMA user_version={VERSION}")
                return
            if version != 0:
                raise ValueError("Dữ liệu thuộc phiên bản khác. Hãy kiểm tra phiên bản MailDesk.")
            columns = {r[1] for r in self.db.execute("PRAGMA table_info(accounts)")}
            if columns:
                if columns != LEGACY:
                    raise ValueError("Cấu trúc dữ liệu không tương thích. Đã dừng nâng cấp.")
                self._backup()
                self.db.execute("ALTER TABLE accounts RENAME TO old_accounts")
            for sql in SCHEMA:
                self.db.execute(sql)
            self.db.execute(ADD_PASSWORD)
            if columns:
                for old in self.db.execute("SELECT * FROM old_accounts"):
                    done = old["state"] == DONE
                    address = gmail_address(old["address"])
                    empty = (None, None)
                    self.db.execute("""INSERT INTO accounts
                        (id,proposed,proposed_key,actual,actual_key,state,created_at,updated_at,confirmed_at)
                        VALUES (?,?,?,?,?,?,?,?,?)""",
                        (old["id"], *(empty if done else address), *(address if done else empty),
                         old["state"], old["created_at"], old["updated_at"], old["confirmed_at"]))
                    self._event(old["id"], None, old["state"], utcnow(), "Nâng cấp dữ liệu")
                self.db.execute("DROP TABLE old_accounts")
            self.db.execute(f"PRAGMA user_version={VERSION}")

    def _event(self, idx, prev, state, now, event):
        self.db.execute("""INSERT INTO history(account_id,previous,state,changed_at,event)
                          VALUES(?,?,?,?,?)""", (idx, prev, state, now, event))

    def history(self, idx):
        return self.db.execute("SELECT * FROM history WHERE account_id=? ORDER BY seq DESC",
                               (idx,)).fetchall()

    def _check(self, key, idx=0):
        match = self.db.execute("""SELECT id FROM accounts WHERE
            (proposed_key=? OR actual_key=?) AND id<>?""", (key, key, idx)).fetchone()
        if match:
            raise Duplicate(f"Trùng với dòng #{match[0]} trong sổ hoặc kho lưu trữ. "
                            "Kiểm tra trùng bỏ qua chữ hoa và dấu chấm.")

    def _insert(self, raw, name):
        name = clean_name(name)
        addr, key = gmail_address(raw)
        self._check(key)
        now = utcnow()
        idx = self.db.execute("""INSERT INTO accounts
            (name,name_key,proposed,proposed_key,state,created_at,updated_at)
            VALUES(?,?,?,?,?,?,?)""", (name, fold(name), addr, key, DRAFT, now, now)).lastrowid
        if os.name == "nt":
            # Mã và ngày tạo không đổi khi sửa dự kiến hoặc xác nhận một địa chỉ khác.
            encrypted = vault.protect(vault.generate_password(), idx, now)
            self.db.execute("UPDATE accounts SET password_dpapi=? WHERE id=?", (encrypted, idx))
        self._event(idx, None, DRAFT, now, "Thêm dự kiến")
        return idx

    def add(self, raw, name=""):
        with self._write():
            return self._insert(raw, name)

    def import_rows(self, pairs):
        added = []
        with self._write():
            for name, raw in pairs:
                try:
                    added.append(self._insert(raw, name))
                except Duplicate:
                    continue
        return added

    def keys(self):
        return {k for r in self.db.execute("SELECT proposed_key, actual_key FROM accounts")
                for k in r if k}

    def get(self, record_id):
        row = self.db.execute(f"SELECT {FIELDS} FROM accounts WHERE id=?", (record_id,)).fetchone()
        if row is None:
            raise ValueError("Không tìm thấy mục đã chọn.")
        return row

    @staticmethod
    def _where(query="", state=None, archived=False):
        sql, params = "archived=?", [int(archived)]
        if state:
            sql += " AND state=?"
            params.append(state)
        text = fold(query.strip())
        if text:
            sql += """ AND (instr(name_key, ?) OR instr(proposed, ?) OR instr(actual, ?)
                OR instr(proposed_key, ?) OR instr(actual_key, ?) OR CAST(id AS TEXT)=?)"""
            key = text.replace(".", "").removesuffix("@gmailcom") or text
            params.extend([text, text, text, key, key, text.removeprefix("#")])
        return sql, params

    def rows(self, query="", state=None, archived=False, *, limit=None, offset=0):
        clause, params = self._where(query, state, archived)
        sql = f"SELECT {FIELDS} FROM accounts WHERE {clause} ORDER BY id DESC"
        if limit is not None:
            sql += " LIMIT ? OFFSET ?"
            params.extend((limit, offset))
        return self.db.execute(sql, params).fetchall()

    def counts(self, query="", archived=False):
        clause, params = self._where(query, None, archived)
        return dict(self.db.execute(f"SELECT state,count(*) FROM accounts WHERE {clause} GROUP BY state",
                                    params))

    def position(self, idx, query="", state=None, archived=False):
        clause, params = self._where(query, state, archived)
        if not self.db.execute(f"SELECT 1 FROM accounts WHERE {clause} AND id=?", [*params, idx]).fetchone():
            return None
        return self.db.execute(f"SELECT count(*) FROM accounts WHERE {clause} AND id>?",
                               [*params, idx]).fetchone()[0]

    def _active(self, idx, expected=None):
        row = self.get(idx)
        if row["archived"]:
            raise ValueError("Hãy khôi phục dòng trước khi thay đổi.")
        if expected and expected != row["updated_at"]:
            raise ValueError("Dòng đã thay đổi ở cửa sổ khác. Hãy tải lại danh sách.")
        return row

    def read_password(self, idx, *, expected):
        row = self.db.execute("""SELECT password_dpapi, created_at FROM accounts
            WHERE id=? AND archived=0 AND updated_at=?""", (idx, expected)).fetchone()
        if row is None:
            raise ValueError("Dòng đã thay đổi. Hãy đóng hộp thoại và nhấn F5.")
        if row["password_dpapi"] is None:
            raise ValueError("Chưa lưu mật khẩu cho tài khoản này.")
        return vault.unprotect(row["password_dpapi"], idx, row["created_at"])

    def set_password(self, idx, password, *, expected):
        with self._write():
            row = self._active(idx, expected)
            encrypted = None if password is None else vault.protect(password, idx, row["created_at"])
            now = utcnow()
            self.db.execute("UPDATE accounts SET password_dpapi=?, updated_at=? WHERE id=?",
                            (encrypted, now, idx))
            self._event(idx, row["state"], row["state"], now,
                        "Xóa mật khẩu trên máy" if password is None else "Lưu mật khẩu trên máy")

    def edit(self, idx, raw, name=None, *, expected=None):
        with self._write():
            old = self._active(idx, expected)
            if old["state"] == DONE:
                raise ValueError("Đặt lại xác nhận trước khi sửa dự kiến.")
            address, key = gmail_address(raw)
            name = old["name"] if name is None else clean_name(name)
            self._check(key, idx)
            now = utcnow()
            self.db.execute("""UPDATE accounts SET proposed=?, proposed_key=?, name=?, name_key=?,
                            updated_at=? WHERE id=?""", (address, key, name, fold(name), now, idx))
            self._event(idx, old["state"], old["state"], now, "Sửa dự kiến")

    def update(self, record_id, state, actual=None, *, expected=None):
        if state not in STATES:
            raise ValueError("Trạng thái không hợp lệ.")
        if state != DONE and actual is not None:
            raise ValueError("Chỉ nhập địa chỉ thực tế khi xác nhận.")
        with self._write():
            old = self._active(record_id, expected)
            if old["state"] == DONE and state != DRAFT:
                raise ValueError("Cần đặt lại dự kiến trước khi đổi trạng thái.")
            if state == old["state"]:
                return old
            address = key = None
            if state == DONE:
                if not actual:
                    raise ValueError("Hãy nhập địa chỉ Gmail thực tế đã tạo.")
                address, key = gmail_address(actual)
                self._check(key, record_id)
            now = utcnow()
            self.db.execute("""UPDATE accounts SET state=?, actual=?, actual_key=?,
                updated_at=?, confirmed_at=? WHERE id=?""",
                (state, address, key, now, now if state == DONE else None, record_id))
            if old["state"] == DONE:
                self.db.execute("UPDATE accounts SET password_dpapi=NULL WHERE id=?", (record_id,))
            self._event(record_id, old["state"], state, now, "Đổi trạng thái")
            return self.get(record_id)

    def delete(self, idx, *, expected):
        """Xóa một bản ghi và các tham chiếu trong cùng giao dịch."""
        with self._write():
            if self.get(idx)["updated_at"] != expected:
                raise ValueError("Dòng đã thay đổi. Nhấn F5 và kiểm tra lại trước khi xóa.")
            self.db.execute("UPDATE session SET selected=NULL WHERE selected=?", (idx,))
            self.db.execute("DELETE FROM history WHERE account_id=?", (idx,))
            self.db.execute("DELETE FROM accounts WHERE id=?", (idx,))

    def archive(self, idx, archived=True, *, expected=None):
        with self._write():
            row = self.get(idx)
            if expected is not None and row["updated_at"] != expected:
                raise ValueError("Dòng đã thay đổi. Nhấn F5 và kiểm tra lại.")
            if bool(row["archived"]) == archived:
                return
            now = utcnow()
            self.db.execute("UPDATE accounts SET archived=?, updated_at=? WHERE id=?",
                            (int(archived), now, idx))
            self._event(idx, row["state"], row["state"], now, "Lưu trữ" if archived else "Khôi phục")

    def save_session(self, query, state, archived, selected):
        with self._write():
            self.db.execute("""INSERT OR REPLACE INTO session
                            VALUES(1,?,?,?,(SELECT id FROM accounts WHERE id=?))""",
                            (query, state, int(archived), selected))

    def session(self):
        r = self.db.execute("SELECT * FROM session WHERE id=1").fetchone()
        if r:
            return r["query"] or "", r["state"] if r["state"] in STATES else None, bool(r["archived"]), r["selected"]
        return "", None, False, None
