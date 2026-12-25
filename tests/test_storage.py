import sqlite3
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from maildesk.store import Store, VERSION
from maildesk.domain import DRAFT, DONE, PENDING, FAILED, gmail_address, suggest, clean_name


class TestStorage(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "Thử nâng cấp" / "sổ.sqlite3"
        self.path.parent.mkdir()

    def open(self):
        db = Store(self.path)
        self.addCleanup(db.close)
        return db

    def test_delete_archived_account_with_session(self):
        db = self.open()
        keep = db.add("keepuser")
        idx = db.add("deleteuser")
        db.update(idx, DONE, "confirmedname")
        db.archive(idx)
        db.save_session("delete", DONE, True, idx)
        db.delete(idx, expected=db.get(idx)["updated_at"])
        self.assertEqual(db.session(), ("delete", DONE, True, None))
        self.assertFalse(db.history(idx))
        self.assertTrue(db.history(keep))
        self.assertEqual(db.keys(), {"keepuser"})
        with self.assertRaises(ValueError):
            db.get(idx)
        db.save_session("", None, False, idx)
        self.assertIsNone(db.session()[3])
        db.add("confirmed.name")

    def test_delete_conflict_and_rollback(self):
        db = self.open()
        idx = db.add("conflict01")
        stale = db.get(idx)["updated_at"]
        self.open().edit(idx, "newname01")
        with self.assertRaises(ValueError):
            db.delete(idx, expected=stale)
        db.save_session("", None, False, idx)
        before = db.history(idx)
        db.db.execute("""CREATE TRIGGER stop_delete BEFORE DELETE ON accounts
                         BEGIN SELECT RAISE(ABORT, 'cancel'); END""")
        with self.assertRaises(sqlite3.IntegrityError):
            db.delete(idx, expected=db.get(idx)["updated_at"])
        self.assertEqual(db.history(idx), before)
        self.assertEqual(db.session()[3], idx)
        self.assertEqual(db.get(idx)["proposed"], "newname01@gmail.com")

    def legacy(self):
        db = sqlite3.connect(self.path)
        with db:
            db.execute("""CREATE TABLE accounts (id INTEGER PRIMARY KEY, address TEXT NOT NULL,
                canonical TEXT UNIQUE NOT NULL,state TEXT NOT NULL,created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,confirmed_at TEXT)""")
            now = "2024-01-05T12:11:25+00:00"
            for idx, state in enumerate((DRAFT, DONE, FAILED, PENDING), 7):
                db.execute("INSERT INTO accounts VALUES(?,?,?,?,?,?,?)",
                           (idx, f"old.user{idx}@gmail.com", f"olduser{idx}", state, now, now,
                            now if state == DONE else None))
        db.close()

    def test_migrate_and_backup(self):
        self.legacy()
        db = self.open()
        self.assertEqual(db.db.execute("PRAGMA user_version").fetchone()[0], VERSION)
        self.assertEqual(db.get(7)["proposed"], "old.user7@gmail.com")
        self.assertEqual(db.get(8)["actual"], "old.user8@gmail.com")
        self.assertIsNone(db.get(8)["proposed"])
        self.assertEqual(db.get(10)["state"], PENDING)
        copy = sqlite3.connect(db.backup_path)
        self.addCleanup(copy.close)
        self.assertEqual(copy.execute("PRAGMA integrity_check").fetchone()[0], "ok")
        self.assertEqual(copy.execute("SELECT count(address) FROM accounts").fetchone()[0], 4)
        self.assertEqual(copy.execute("PRAGMA user_version").fetchone()[0], 0)
        self.assertIsNone(self.open().backup_path)
        db.update(8, DRAFT)
        self.assertFalse(db.get(8)["proposed"])
        db.edit(8, "newdraft")
        self.assertEqual(db.get(8)["proposed"], "newdraft@gmail.com")

    def test_migration_failure_rolls_back(self):
        self.legacy()
        with patch.object(Store, "_event", side_effect=RuntimeError), self.assertRaises(RuntimeError):
            self.open()
        copy = sqlite3.connect(self.path)
        self.addCleanup(copy.close)
        self.assertEqual(copy.execute("SELECT count(address) FROM accounts").fetchone()[0], 4)
        self.assertEqual(copy.execute("PRAGMA user_version").fetchone()[0], 0)
        self.assertEqual(len(self.open().rows()), 4)

    def test_future_version_rejected(self):
        db = self.open()
        db.db.execute("PRAGMA user_version=77")
        with self.assertRaises(ValueError):
            self.open()
        self.assertEqual(db.db.execute("PRAGMA user_version").fetchone()[0], 77)

    def test_state_change_rolls_back_if_history_fails(self):
        db = self.open()
        idx = db.add("testing101")
        db.db.execute("""CREATE TRIGGER bad BEFORE INSERT ON history
                       BEGIN SELECT RAISE(ABORT,'rollback'); END""")
        with self.assertRaises(sqlite3.IntegrityError):
            db.update(idx, DONE, "other101")
        self.assertEqual(db.get(idx)["state"], DRAFT)
        self.assertIsNone(db.get(idx)["actual"])
        self.assertEqual(len(db.history(idx)), 1)

    def test_batch_atomic(self):
        db = self.open()
        with self.assertRaises(ValueError):
            db.import_rows([("", "testing102"), ("", "=bad")])
        self.assertEqual(db.rows(), [])

    def test_cross_field_duplicates(self):
        db = self.open()
        idx = db.add("name.101")
        j = db.add("name.102")
        db.update(idx, DONE, "other101")
        self.assertEqual(db.get(idx)["proposed"], "name.101@gmail.com")
        for raw in ("name101", "Other.101"):
            with self.assertRaises(ValueError):
                db.edit(j, raw)
            with self.assertRaises(ValueError):
                db.update(j, DONE, raw)
        db.archive(idx)
        with self.assertRaises(ValueError):
            db.add("o.ther101")
        with self.assertRaises(ValueError):
            db.update(idx, DRAFT)
        db.archive(idx, False)
        db.update(idx, DRAFT)
        self.assertIsNone(db.get(idx)["actual"])
        self.assertEqual(db.get(idx)["address"], "name.101@gmail.com")
        db.update(idx, DONE, "NAME101")
        self.assertEqual(db.get(idx)["address"], "name101@gmail.com")
        self.assertEqual(db.history(idx)[0]["previous"], DRAFT)

    def test_concurrent_change(self):
        db = self.open()
        idx = db.add("testing103")
        old = db.get(idx)["updated_at"]
        self.open().update(idx, PENDING)
        with self.assertRaises(ValueError):
            db.edit(idx, "testing104", expected=old)

    def test_session_and_search(self):
        db = self.open()
        i = db.add("hoangphuc")
        db.edit(i, "new.phuc", "Đặng Hoàng Phúc")
        for state in (PENDING, FAILED, DRAFT, FAILED):
            db.update(i, state)
        self.assertEqual(len(db.rows("DANG HOANG", FAILED)), 1)
        self.assertEqual(db.position(i, "NEWPHUC"), 0)
        db.archive(i)
        db.save_session("phuc", FAILED, True, i)
        db.close()
        db = self.open()
        self.assertEqual(db.session(), ("phuc", FAILED, True, i))
        self.assertEqual(db.rows(), [])
        self.assertEqual(db.counts("phuc", True), {FAILED: 1})
        db.archive(i, False)
        self.assertEqual(db.rows("#1")[0]["id"], i)

    def test_no_formula_or_unicode_confusion(self):
        for raw in ("abc@GMAIL.COM@GMAIL.COM", "badabc.", "Kelvin12", "+abcdef", "abc=ghi", "=hello1", "abc\nabc"):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                gmail_address(raw)
        for raw in ("=a", "+xin", "-test", "@name", " a\nb", "123456", None):
            with self.assertRaises(ValueError):
                clean_name(raw)
        self.assertEqual(suggest("ĐẶNG  Thị Ánh"), "dangthianh")
