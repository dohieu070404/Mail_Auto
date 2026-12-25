from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from openpyxl import Workbook, load_workbook

from maildesk.domain import DONE, DRAFT, FAILED, PENDING
from maildesk.importer import (HEADERS, MAX_FILE, MAX_ROWS, VALID, DUPLICATE, INVALID,
                               preview, commit_preview)
from maildesk.report import export_confirmed, save_template, _row
from maildesk.store import Store


class TestExcel(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.dir = Path(folder.name)
        self.store = Store(self.dir / "db.sqlite3")
        self.addCleanup(self.store.close)
        self.path = self.dir / "Kiểm thử.xlsx"

    def make(self, *rows, header=HEADERS):
        w = Workbook()
        w.active.append(header)
        for row in rows:
            w.active.append(row)
        w.save(self.path)
        w.close()

    def test_empty_template(self):
        save_template(self.path)
        w = load_workbook(self.path)
        self.addCleanup(w.close)
        self.assertEqual(list(w.active.values), [HEADERS])
        with self.assertRaisesRegex(ValueError, "chưa có dữ liệu"):
            preview(self.path, set())

    def test_mixed_lines_and_reimport(self):
        self.store.add("olduser")
        self.make(("Trần Thị Đào", None), (None, "old.user"), (None, None),
                  (None, "tran.thidao"), ("Long", "long123"), ("Bad", "bad..user"),
                  ("-oops", "userxyz"), ("Đỗ A", None))
        rows = preview(self.path, self.store.keys())
        self.assertEqual([r.status for r in rows], [VALID, DUPLICATE, DUPLICATE, VALID, INVALID, INVALID, INVALID])
        self.assertEqual(rows[2].line, 5)
        self.assertEqual(rows[0].address, "tranthidao@gmail.com")
        self.assertEqual(len(self.store.rows()), 1)
        self.assertEqual(len(commit_preview(self.store, rows)), 2)
        self.assertEqual(commit_preview(self.store, rows), [])
        self.assertNotIn(VALID, [r.status for r in preview(self.path, self.store.keys())])
        self.assertEqual(self.store.counts(), {DRAFT: 3})

    def test_recheck_at_commit(self):
        self.make(("", "freshname"))
        rows = preview(self.path, set())
        self.store.add("fresh.name")
        self.assertEqual(commit_preview(self.store, rows), [])

    def test_reject_formulas_errors_columns(self):
        for item in ("=1+1", "#REF!", "#DIV/0!"):
            self.make(("", "freshname"), ("", item))
            with self.subTest(item=item), self.assertRaises(ValueError):
                preview(self.path, set())
        for header in (("HoTen", "OTP"), (*HEADERS, "Password"), ("HoTen", "EmailDuKien", "Mật khẩu")):
            self.make(header=header)
            with self.assertRaises(ValueError):
                preview(self.path, set())
        self.make(("", "freshname", "other"))
        with self.assertRaises(ValueError):
            preview(self.path, set())

    def test_macro_corrupt_and_size(self):
        self.make(("", "freshname"))
        with ZipFile(self.path, "a") as f:
            f.writestr("xl/vbaProject.bin", b"")
        with self.assertRaisesRegex(ValueError, "macro"):
            preview(self.path, set())
        for payload in (b"invalid", bytes(MAX_FILE + 1)):
            self.path.write_bytes(payload)
            with self.assertRaises(ValueError):
                preview(self.path, set())
        with self.assertRaises(ValueError):
            preview(self.path.with_suffix(".xlsm"), set())

    def test_sparse_limit(self):
        book = Workbook()
        book.active.append(HEADERS)
        book.active.cell(MAX_ROWS + 2, 1, "Long")
        book.save(self.path)
        book.close()
        with self.assertRaisesRegex(ValueError, "10.000"):
            preview(self.path, set())

    def test_protected_text(self):
        w = Workbook()
        _row(w.active, ("=1+1", "+1", "@test", "-1", "#REF!"))
        w.save(self.path)
        w.close()
        w = load_workbook(self.path)
        self.addCleanup(w.close)
        self.assertEqual([c.data_type for c in w.active[1]], ["s"] * 5)

    def test_filtered_and_archived_report(self):
        for idx, state in enumerate((DRAFT, PENDING, FAILED, DONE, DONE, DONE)):
            i = self.store.add(f"user000{idx}")
            self.store.update(i, state, f"actual{idx}" if state == DONE else None)
        self.store.archive(i)
        self.assertEqual(export_confirmed(self.store, self.path), 2)
        self.assertEqual(export_confirmed(self.store, self.path, "user0003"), 1)
        book = load_workbook(self.path)
        self.addCleanup(book.close)
        self.assertEqual(book.sheetnames, ["Đã xác nhận", "Tổng hợp"])
        self.assertEqual(book.active["B2"].value, "actual3@gmail.com")
        self.assertIn("UTC", book.active["C1"].value)
        self.assertIsInstance(book.active["C2"].value, datetime)
        self.assertEqual(book.active.freeze_panes, "A2")
        self.assertEqual(book.active.auto_filter.ref, "A1:D2")
        self.assertEqual(book.worksheets[1]["B2"].value, 1)
        for args in ({"archived": True}, {"state": FAILED}, {"query": "unknown"}):
            with self.assertRaises(ValueError):
                export_confirmed(self.store, self.dir / "empty.xlsx", **args)
        self.assertFalse((self.dir / "empty.xlsx").exists())

    def test_failed_save_keeps_destination(self):
        self.path.write_bytes(b"original")
        with patch.object(Workbook, "save", side_effect=PermissionError), self.assertRaises(PermissionError):
            save_template(self.path)
        self.assertEqual(self.path.read_bytes(), b"original")
        self.assertEqual(list(self.dir.glob("*.xlsx")), [self.path])
