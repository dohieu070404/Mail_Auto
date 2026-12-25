import os
from pathlib import Path
from tempfile import TemporaryDirectory
import threading
import time
import tkinter as tk
from tkinter import ttk
import unittest
from unittest.mock import patch

from openpyxl import Workbook, load_workbook

from maildesk.domain import DRAFT, PENDING, DONE, FAILED
from maildesk.importer import HEADERS
from maildesk.password_dialog import MASK, PasswordDialog
from maildesk.signup import BLOCKED, SIGNUP_HELP
from maildesk.store import Store
from maildesk.ui import Desk, PAGE, SCOPE


def children(parent):
    for widget in parent.winfo_children():
        yield widget
        yield from children(widget)


class Desktop(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.file = self.folder / "Danh sách 01.xlsx"
        self.db = Store(self.folder / "db.sqlite3")
        self.addCleanup(self.db.close)
        self.errors = []
        self.launch()

    def launch(self):
        try:
            self.root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(str(exc))
        self.root.report_callback_exception = lambda _, exc, __: self.errors.append(exc)
        self.ui = Desk(self.root, self.db)
        self.root.update()

    def tearDown(self):
        if self.root:
            self.root.destroy()
        self.assertFalse(self.errors)

    def add(self, name="testing001"):
        self.ui.user.set(name)
        self.ui.add()
        return self.ui.selected()

    def test_delete_row_cancel_then_confirm(self):
        self.assertTrue(self.ui.delete_btn.instate(["disabled"]))
        idx = self.add()
        self.ui.edit()
        with patch("maildesk.ui.messagebox.askyesno", return_value=False) as ask:
            self.ui.delete_btn.invoke()
            self.assertEqual(ask.call_args.kwargs["default"], "no")
            self.assertEqual(self.ui.selected(), idx)
            self.assertEqual(len(self.db.rows()), 1)
        with patch("maildesk.ui.messagebox.askyesno", return_value=True):
            self.ui.delete_btn.invoke()
        self.assertFalse(self.ui.grid.get_children())
        self.assertFalse(self.db.rows())
        self.assertIsNone(self.ui.editing)
        self.assertTrue(self.ui.delete_btn.instate(["disabled"]))

    def test_create_gmail_cancel_and_save(self):
        self.ui.name.set("Đỗ An")
        with patch("maildesk.ui.signup_options", return_value=None), \
                patch("maildesk.ui.run_signup") as run:
            self.ui.create_button.invoke()
            run.assert_not_called()
            self.assertEqual(self.db.rows(), [])
        self.assertTrue(self.ui.user.get().startswith("doan"))
        with patch("maildesk.ui.signup_options", return_value=(True, {})), \
                patch("maildesk.ui.run_signup", return_value=None) as run:
            self.ui.create_button.invoke()
            run.assert_called_once()
            row = self.db.get(self.ui.selected())
            self.assertEqual(row["state"], DRAFT)
            self.assertEqual(run.call_args.args[:2], ("Đỗ An", row["proposed"]))
            self.assertEqual(run.call_args.args[2],
                             self.db.read_password(row["id"], expected=row["updated_at"]))
            self.assertFalse(self.ui.busy)

    def test_signup_error_keeps_draft(self):
        self.ui.user.set("testform001")
        with patch("maildesk.ui.signup_options", return_value=(True, {})), \
                patch("maildesk.ui.run_signup", return_value="Không mở được phiên") as run:
            with self.assertRaisesRegex(ValueError, "Không mở được phiên"):
                self.ui.create_gmail()
            self.assertEqual(self.db.get(self.ui.selected())["state"], DRAFT)
            self.assertFalse(self.ui.busy)
            self.ui.user.set("test.form001")
            with self.assertRaises(ValueError):
                self.ui.create_gmail()
            run.assert_called_once()

    def test_signup_dialog_and_help_after_rejection(self):
        self.ui.name.set("Đỗ An")

        def fill_options():
            win = next(w for w in self.root.winfo_children() if isinstance(w, tk.Toplevel))
            next(w for w in children(win) if type(w) is ttk.Entry).insert(0, "29/02/2000")
            next(w for w in children(win) if isinstance(w, ttk.Combobox)).set("Nữ")
            next(w for w in children(win) if isinstance(w, ttk.Button)
                 and w.cget("text") == "Tự điền").invoke()

        self.root.after(120, fill_options)
        with patch("maildesk.ui.run_signup", return_value=BLOCKED) as run, \
                patch("maildesk.ui.messagebox.askyesno", return_value=True), \
                patch("maildesk.ui.webbrowser.open", return_value=True) as browser:
            self.ui.create_gmail()
            browser.assert_called_once_with(SIGNUP_HELP, new=2)
            self.assertEqual(run.call_args.args[-1]["year"], "2000")
            self.assertIn("nữ", run.call_args.args[-1]["gender"])
            idx = self.ui.selected()
            self.assertEqual(self.db.get(idx)["state"], DRAFT)
            self.assertTrue(self.ui.fill_btn.instate(["!disabled"]))
            with patch("maildesk.ui.signup_options", return_value=(False, {})):
                self.ui.fill_btn.invoke()
            run.assert_called_once()
            self.assertEqual(browser.call_count, 2)
            self.assertEqual(len(self.db.rows()), 1)

    def test_decline_help_after_rejection(self):
        idx = self.add()
        before = self.db.get(idx)
        with patch("maildesk.ui.signup_options", return_value=(True, {})), \
                patch("maildesk.ui.run_signup", return_value=BLOCKED) as run, \
                patch("maildesk.ui.messagebox.askyesno", return_value=False), \
                patch("maildesk.ui.webbrowser.open") as browser:
            self.ui.resume_signup()
            run.assert_called_once()
            browser.assert_not_called()
        self.assertEqual(self.db.get(idx), before)
        self.assertIn("từ chối", self.ui.status.get())

    def test_resume_rechecks_row_before_reading_password(self):
        idx = self.add()
        self.db.archive(idx)
        with patch("maildesk.ui.run_signup") as run, self.assertRaises(ValueError):
            self.ui.resume_signup()
        run.assert_not_called()
        self.assertTrue(self.ui.fill_btn.instate(["disabled"]))

    def test_edit_copy_cancel_and_reset(self):
        idx = self.add()
        self.ui.edit_btn.invoke()
        self.ui.user.set("changeduser")
        self.ui.name.set("Minh Hòa")
        self.ui.save_button.invoke()
        self.ui.copy_btn.invoke()
        self.assertEqual(self.root.clipboard_get(), "changeduser@gmail.com")
        with patch("maildesk.ui.simpledialog.askstring", return_value="finaluser"):
            self.ui.confirm_btn.invoke()
        self.ui.copy()
        self.assertEqual(self.root.clipboard_get(), "finaluser@gmail.com")
        with patch("maildesk.ui.messagebox.askyesno", return_value=False):
            self.ui.state_btn.invoke()
        self.assertEqual(self.db.get(idx)["state"], DONE)
        with patch("maildesk.ui.messagebox.askyesno", return_value=True):
            self.ui.state_btn.invoke()
        self.assertEqual(self.db.get(idx)["state"], DRAFT)
        self.assertIsNone(self.db.get(idx)["confirmed_at"])
        self.assertEqual(self.db.get(idx)["address"], "changeduser@gmail.com")

    def test_cancel_confirmation_and_collision(self):
        self.add()
        idx = self.add("seconduser")
        self.ui.change(FAILED)
        original = dict(self.db.get(idx))
        with patch("maildesk.ui.simpledialog.askstring", return_value=None):
            self.ui.confirm()
        self.assertEqual(dict(self.db.get(idx)), original)
        with patch("maildesk.ui.simpledialog.askstring", return_value="TEST.ING001"):
            with self.assertRaises(ValueError):
                self.ui.confirm()
        self.assertEqual(dict(self.db.get(idx)), original)
        self.assertEqual(len(self.db.history(idx)), 2)

    def test_state_menu(self):
        idx = self.add()
        menu = self.ui.state_menu
        with patch.object(menu, "tk_popup") as popup:
            self.ui.choose_state()
            popup.assert_called_once()
        menu.invoke(1)
        self.assertEqual(self.db.get(idx)["state"], PENDING)

    def test_save_after_local_state_and_refresh_before_signup(self):
        idx = self.add()
        self.ui.edit()
        self.ui.user.set("editafter1")
        self.ui.change(PENDING)
        self.ui.add()
        self.assertEqual(self.db.get(idx)["proposed"], "editafter1@gmail.com")
        self.db.update(idx, DONE, "finaluser")
        with patch("maildesk.ui.webbrowser.open") as browser, self.assertRaises(ValueError):
            self.ui.open_signup()
        browser.assert_not_called()
        self.assertTrue(self.ui.signup_btn.instate(["disabled"]))

    @unittest.skipUnless(os.name == "nt", "Windows DPAPI")
    def test_password_close_cancel_and_stale_selection(self):
        idx = self.add()
        row = self.db.get(idx)
        original = self.db.read_password(idx, expected=row["updated_at"])
        win = PasswordDialog(self.root, self.ui.theme, row, self.db, self.ui._copy_password)
        self.root.update()
        win.generate_btn.invoke()
        win.toggle_btn.invoke()
        self.assertIsNotNone(win.timer)
        win.win.destroy()
        self.assertIsNone(win.timer)
        self.assertEqual(self.db.read_password(idx, expected=row["updated_at"]), original)
        win = PasswordDialog(self.root, self.ui.theme, row, self.db, self.ui._copy_password)
        self.db.update(idx, DONE, "differentuser")
        win.toggle_btn.invoke()
        self.assertEqual(win.entry.get(), MASK)
        self.assertFalse(win.visible)
        win.win.destroy()

    @unittest.skipUnless(os.name == "nt", "Windows DPAPI")
    def test_password_dialog(self):
        idx = self.add()
        ui = self.ui
        self.root.update()
        self.assertTrue(ui.password_btn.winfo_ismapped())
        self.assertEqual(ui.grid.set(str(idx), "password"), MASK)
        row = self.db.get(idx)
        original = self.db.read_password(idx, expected=row["updated_at"])
        self.assertNotIn(original, str(ui.grid.item(str(idx))))
        win = PasswordDialog(self.root, ui.theme, row, self.db, ui._copy_password)
        self.root.update()
        self.assertEqual(win.entry.get(), MASK)
        self.assertTrue(win.save_btn.winfo_ismapped())
        with patch("maildesk.password_dialog.REVEAL_MS", 30):
            win.toggle_btn.invoke()
            self.assertEqual(win.entry.get(), original)
            self.assertEqual(win.entry.cget("show"), "")
            self.root.after(75, self.root.quit)
            self.root.mainloop()
        self.assertEqual(win.entry.get(), MASK)
        win.copy_btn.invoke()
        self.assertEqual(self.root.clipboard_get(), original)
        ui._clear_password_clipboard()
        with self.assertRaises(tk.TclError):
            self.root.clipboard_get()
        win.copy_btn.invoke()
        ui.copy()
        ui._clear_password_clipboard()
        self.assertEqual(self.root.clipboard_get(), row["address"])
        win.generate_btn.invoke()
        replacement = win.entry.get()
        self.assertEqual(len(replacement), 20)
        self.assertNotEqual(replacement, original)
        self.assertEqual(self.db.read_password(idx, expected=row["updated_at"]), original)
        win.save_btn.invoke()
        self.assertTrue(win.changed)
        ui.reload()
        self.assertEqual(self.db.read_password(idx, expected=ui.cached[idx]["updated_at"]), replacement)
        with patch("maildesk.password_dialog.messagebox.askyesno", return_value=True):
            def delete():
                for child in children(self.root):
                    if isinstance(child, ttk.Button) and child.cget("text") == "Xóa":
                        child.invoke()
                        return
            self.root.after(100, delete)
            ui.password_btn.invoke()
        self.assertFalse(self.db.get(idx)["has_password"])
        self.assertEqual(ui.grid.set(str(idx), "password"), "Chưa lưu")
        win = PasswordDialog(self.root, ui.theme, self.db.get(idx), self.db, ui._copy_password)
        win.entry.insert(0, "Example-Test-123")
        win.save_btn.invoke()
        self.assertEqual(self.db.read_password(idx, expected=self.db.get(idx)["updated_at"]),
                         "Example-Test-123")

    def test_paged_thousand_rows_session_restore(self):
        ui = self.ui
        start = time.perf_counter()
        ids = self.db.import_rows([("Đỗ Minh", f"sample{n:04}") for n in range(1000)])
        ui.refresh()
        self.root.update()
        elapsed = time.perf_counter() - start
        self.assertEqual(len(ui.grid.get_children()), PAGE)
        self.assertEqual(len(self.db.rows()), 1000)
        self.assertTrue(ui.next.winfo_ismapped())
        ui.next.invoke()
        self.assertEqual(ui.selected(), ids[-PAGE - 1])
        ui.query.set("do minh")
        ui.refresh(ids[30])
        self.assertEqual(ui.selected(), ids[30])
        self.assertEqual(ui.page, 8)
        print(f"\n1000 records, insert + first page = {elapsed:.3f} s")
        ui.close()
        self.root = None
        self.launch()
        self.assertEqual(self.ui.selected(), ids[30])
        self.assertEqual(self.ui.query.get(), "do minh")
        self.ui.archive_btn.invoke()
        self.ui.archive_view.invoke()
        self.ui.focus_first()
        self.ui.enable()
        self.ui.archive_btn.invoke()
        self.assertFalse(self.db.get(ids[30])["archived"])

    def test_excel_cancel_and_overwrite(self):
        idx = self.add()
        self.ui.change(PENDING)
        with self.assertRaises(ValueError):
            self.ui.export()
        self.db.update(idx, DONE, "realuser")
        self.ui.refresh()
        self.ui.scope.set(SCOPE[1])
        self.ui.query.set("unknown")
        with self.assertRaises(ValueError):
            self.ui.export()
        self.ui.clear()
        with patch("maildesk.ui.filedialog.asksaveasfilename", return_value=""):
            self.ui.export()
        self.assertFalse(self.file.exists())
        self.file.write_bytes(b"existing")
        with patch("maildesk.ui.filedialog.asksaveasfilename", return_value=str(self.file)) as dialog:
            with patch("maildesk.ui.messagebox.askyesno", return_value=False):
                self.ui.export()
            self.assertIn("1 địa chỉ", dialog.call_args.kwargs["title"])
            self.assertEqual(self.file.read_bytes(), b"existing")
            with patch("maildesk.ui.messagebox.askyesno", return_value=True):
                self.ui.export()
        w = load_workbook(self.file)
        self.assertEqual(w.active["B2"].value, "realuser@gmail.com")
        w.close()

    def test_import_preview_cancel_and_accept(self):
        book = Workbook()
        book.active.append(HEADERS)
        book.active.append(["Minh Anh", "testing001"])
        book.active.append(["Lê Hà", "invalid+1"])
        book.save(self.file)
        book.close()

        def click_preview(title):
            for w in children(self.root):
                if isinstance(w, ttk.Button) and w.cget("text") == title and w.winfo_ismapped():
                    w.invoke()
                    return
            self.root.after(50, click_preview, title)

        with patch("maildesk.ui.filedialog.askopenfilename", return_value=str(self.file)):
            self.root.after(50, click_preview, "Hủy")
            self.ui.import_file()
            self.assertFalse(self.db.rows())
            self.root.after(50, click_preview, "Nhập 1 dòng")
            self.ui.import_file()
            self.assertEqual(self.db.counts(), {DRAFT: 1})

    def test_task_queue(self):
        main_id = threading.get_ident()
        heartbeat = []
        def slow():
            time.sleep(.12)
            return threading.get_ident()
        self.root.after(25, lambda: heartbeat.append((threading.get_ident(), self.ui.busy)))
        self.assertNotEqual(self.ui._task("Kiểm thử", slow), main_id)
        self.assertEqual(heartbeat, [(main_id, True)])
        with self.assertRaises(ZeroDivisionError):
            self.ui._task("Kiểm thử", lambda: 1 / 0)
        self.assertFalse(self.ui.busy)
        self.assertIsNone(self.root.grab_current())

    def test_keys_and_details(self):
        ui = self.ui
        ui.email_input.focus_force()
        self.root.update()
        ui.user.set("keysuser")
        ui.email_input.event_generate("<Return>")
        self.root.update()
        self.assertEqual(len(self.db.rows()), 1)
        self.root.event_generate("<Control-f>")
        self.root.update()
        self.assertEqual(self.root.focus_get(), ui.search)
        with patch("maildesk.ui.messagebox.showerror") as error:
            self.root.event_generate("<Control-e>")
            self.root.update()
            self.assertTrue(error.called)
        self.assertEqual(ui.name_input.tk_focusNext().cget("text"), "Gợi ý")
        self.assertEqual(ui.email_input.tk_focusNext(), ui.save_button)
        ui.search.event_generate("<Return>")
        self.root.update()
        self.assertEqual(self.root.focus_get(), ui.grid)
        def exit_details():
            for widget in self.root.winfo_children():
                if isinstance(widget, tk.Toplevel):
                    widget.destroy()
        self.root.after(90, exit_details)
        ui.detail()
