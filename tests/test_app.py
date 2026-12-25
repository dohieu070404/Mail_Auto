from pathlib import Path
from tempfile import TemporaryDirectory
import tkinter as tk
import unittest
from unittest.mock import patch

from openpyxl import load_workbook
from maildesk.report import export_confirmed
from maildesk.store import Store, gmail_address, suggest, DONE, DRAFT, PENDING, FAILED
from maildesk.ui import Desk, SIGNUP


class Fixture(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.db = self.folder / "demo.sqlite3"
        self.store = Store(self.db)
        self.addCleanup(self.store.close)
        self.out = self.folder / "Báo cáo.xlsx"
        self.idx = self.store.add("demoUser01")


class TestCore(Fixture):
    def test_vietnamese(self):
        self.assertEqual(suggest(" Đỗ Minh Hiếu "), "dominhhieu")

    def test_invalid(self):
        for name in ["", "a.b", "a" * 31, "=1+2", "ab..cdef", "demo@gmail.com.vn",
                     "name+tag@gmail.com", ".demo123", "demoname@outlook.com"]:
            with self.subTest(name=name), self.assertRaises(ValueError):
                gmail_address(name)

    def test_duplicate(self):
        with self.assertRaises(ValueError):
            self.store.add(" DEMO.user01@GMAIL.COM ")

    def test_persistence_and_search(self):
        self.store.update(self.idx, PENDING)
        self.store.close()
        reopened = Store(self.db)
        self.addCleanup(reopened.close)
        self.assertEqual(reopened.rows("USER", PENDING)[0]["address"], "demouser01@gmail.com")
        self.assertFalse(reopened.rows("Demo", DONE))

    def test_explicit_confirmation(self):
        for state in (DONE, "OK"):
            with self.assertRaises(ValueError):
                self.store.update(self.idx, state)
        self.assertEqual(self.store.get(self.idx)["state"], DRAFT)

    def test_conflict_keeps_previous_state(self):
        self.store.add("otheruser")
        with self.assertRaises(ValueError):
            self.store.update(self.idx, DONE, "other.user")
        self.assertEqual(self.store.get(self.idx)["state"], DRAFT)
        self.assertEqual(self.store.get(self.idx)["address"], "demouser01@gmail.com")

    def test_xlsx(self):
        for n, state in enumerate((DRAFT, PENDING, FAILED)):
            self.store.update(self.store.add(f"testmail{n}"), state)
        self.store.update(self.idx, DONE, "actualuser")
        self.assertEqual(export_confirmed(self.store, self.out), 1)
        book = load_workbook(self.out)
        try:
            self.assertEqual(book.active.max_row, 2)
            self.assertEqual(book.active.max_column, 4)
            self.assertEqual(book.active["B2"].value, "actualuser@gmail.com")
            self.assertTrue(book.active["C2"].is_date)
            self.assertEqual(book.active["D2"].value, DONE)
            self.assertFalse(any(c.data_type == "f" for row in book.active for c in row))
        finally:
            book.close()

    def test_undo(self):
        self.store.update(self.idx, DONE, "actualuser")
        self.store.update(self.idx, DRAFT)
        self.assertIsNone(self.store.get(self.idx)["confirmed_at"])
        with self.assertRaises(ValueError):
            export_confirmed(self.store, self.out)
        self.assertFalse(self.out.exists())

    def test_locked_file(self):
        self.out.write_bytes(b"old")
        self.store.update(self.idx, DONE, "actualuser")
        with patch("maildesk.report.os.replace", side_effect=PermissionError), self.assertRaises(PermissionError):
            export_confirmed(self.store, self.out)
        self.assertEqual(self.out.read_bytes(), b"old")
        self.assertEqual(list(self.folder.glob("*.xlsx")), [self.out])


class TestInterface(Fixture):
    def setUp(self):
        super().setUp()
        try:
            self.root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(str(exc))
        self.addCleanup(self.root.destroy)
        self.ui = Desk(self.root, self.store)
        self.root.update()

    def test_manual_flow(self):
        ui = self.ui
        ui.name.set("Đỗ Minh Hiếu")
        ui.propose()
        ui.add()
        idx = ui.selected()
        with patch("maildesk.ui.webbrowser.open", return_value=True) as browser:
            ui.open_signup()
            browser.assert_called_once_with(SIGNUP, new=2)
        self.assertEqual(self.store.get(idx)["state"], DRAFT)
        ui.change(PENDING)
        with patch("maildesk.ui.simpledialog.askstring", return_value=None):
            ui.confirm()
        self.assertEqual(self.store.get(idx)["state"], PENDING)
        with patch("maildesk.ui.simpledialog.askstring", return_value="actualdemo"):
            ui.confirm()
        self.assertEqual(self.store.get(idx)["state"], DONE)
        ui.query.set("unknown")
        self.assertFalse(ui.grid.get_children())
        with patch("maildesk.ui.filedialog.asksaveasfilename", return_value=str(self.out)):
            ui.export()
        self.assertTrue(self.out.exists())

    def test_no_selection(self):
        self.assertTrue(all(b.instate(["disabled"]) for b in self.ui.buttons))
        with self.assertRaises(ValueError):
            self.ui.selected()
