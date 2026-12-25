"""Xem và thay mật khẩu của một dòng. Chỉ giải mã khi người dùng yêu cầu."""
import sqlite3
import tkinter as tk
from tkinter import messagebox, ttk

from .vault import generate_password
from .widgets import MUTED, WHITE

MASK = "••••••••"
REVEAL_MS = 15_000


class PasswordDialog:
    def __init__(self, parent, theme, row, store, copy_password):
        self.row = row
        self.store = store
        self.copy_password = copy_password
        self.changed = self.editing = self.visible = False
        self.timer = None
        self.win = win = theme.modal(parent, "Tài khoản và mật khẩu", 570, 365)
        p = theme.px
        body = tk.Frame(win, bg=WHITE, padx=p(20), pady=p(16))
        body.pack(fill="both", expand=True)
        theme.label(body, "Gmail thực tế" if row["actual"] else "Gmail dự kiến",
                    13, True, MUTED).pack(anchor="w")
        account = ttk.Entry(body, font=theme.font(16, True), exportselection=False)
        account.insert(0, row["address"])
        account.configure(state="readonly")
        account.pack(fill="x", pady=(p(4), p(12)))
        self.caption = theme.label(body, "Mật khẩu đã lưu", 13, True, MUTED)
        self.caption.pack(anchor="w")
        line = tk.Frame(body, bg=WHITE)
        line.pack(fill="x", pady=(p(4), p(8)))
        self.entry = ttk.Entry(line, show="•", exportselection=False, font=theme.font(15))
        self.entry.pack(side="left", expand=True, fill="x")

        def button(box, title, action, style="Plain", side="left"):
            btn = ttk.Button(box, text=title, command=action, style=style + ".TButton", width=0)
            btn.pack(side=side, padx=p(3))
            return btn

        self.toggle_btn = button(line, "Hiện", self.toggle, "Soft")
        self.copy_btn = button(line, "Sao chép", self.copy)
        tools = tk.Frame(body, bg=WHITE)
        tools.pack(fill="x")
        self.generate_btn = button(tools, "Tạo mới", lambda: self.edit(generate_password()), "Soft")
        self.edit_btn = button(tools, "Nhập khác", lambda: self.edit(""))
        self.delete_btn = button(tools, "Xóa", self.remove, side="right")
        footer = tk.Frame(body, bg=WHITE)
        footer.pack(side="bottom", fill="x")
        self.save_btn = button(footer, "Lưu trên máy", self.save, "Main", "right")
        button(footer, "Đóng", win.destroy, side="right")
        self.note = theme.label(body, size=13, color=MUTED, justify="left",
                                wraplength=p(475))
        self.note.pack(anchor="w", pady=p(10))
        if row["has_password"]:
            self.entry.insert(0, MASK)
            self.entry.configure(state="readonly")
            self.save_btn.state(["disabled"])
            self.note.configure(text="Mật khẩu tự ẩn sau 15 giây. Chỉ dùng mật khẩu này nếu bạn "
                                "đã đặt hoặc sẽ đặt nó khi đăng ký trên Google.")
        else:
            self.delete_btn.state(["disabled"])
            self.edit("")
        win.bind("<Deactivate>", self.hide)
        win.bind("<Unmap>", lambda e: self.hide() if e.widget == win else None)
        win.bind("<FocusOut>", lambda e: self.hide() if e.widget == win else None)
        win.bind("<Destroy>", self._destroy)

    def _destroy(self, event):
        if event.widget == self.win and self.timer is not None:
            self.win.after_cancel(self.timer)
            self.timer = None

    def _read(self):
        try:
            return self.store.read_password(self.row["id"], expected=self.row["updated_at"])
        except (ValueError, sqlite3.Error) as exc:
            self.note.configure(text=str(exc) if isinstance(exc, ValueError) else "Không đọc được dữ liệu.")
            return None

    def hide(self, *_):
        if self.timer is not None:
            self.win.after_cancel(self.timer)
            self.timer = None
        if not self.visible or not self.entry.winfo_exists():
            return
        self.visible = False
        self.entry.configure(show="•")
        if not self.editing:
            self.entry.configure(state="normal")
            self.entry.delete(0, "end")
            self.entry.insert(0, MASK)
            self.entry.configure(state="readonly")
        self.toggle_btn.configure(text="Hiện")

    def toggle(self):
        if self.visible:
            self.hide()
            return
        if not self.editing:
            password = self._read()
            if password is None:
                return
            self.entry.configure(state="normal")
            self.entry.delete(0, "end")
            self.entry.insert(0, password)
            self.entry.configure(state="readonly")
        self.entry.configure(show="")
        self.entry.xview_moveto(0)
        self.visible = True
        self.toggle_btn.configure(text="Ẩn")
        self.timer = self.win.after(REVEAL_MS, self.hide)

    def copy(self):
        self.hide()
        password = self._read()
        if password is not None:
            try:
                self.copy_password(password)
            except tk.TclError:
                self.note.configure(text="Không sao chép được mật khẩu. Hãy thử lại.")
                return
            self.note.configure(text="Đã sao chép. MailDesk sẽ thử xóa sau 30 giây. "
                                "Lịch sử clipboard của Windows vẫn có thể lưu mật khẩu.")

    def edit(self, value):
        self.hide()
        self.editing = True
        self.caption.configure(text="Mật khẩu mới")
        self.entry.configure(state="normal")
        self.entry.delete(0, "end")
        self.entry.insert(0, value)
        self.entry.focus_set()
        self.save_btn.state(["!disabled"])
        self.copy_btn.state(["disabled"])
        self.note.configure(text="Chọn Tạo mới hoặc nhập mật khẩu rồi lưu. Thao tác này chỉ cập nhật "
                            "MailDesk, không thay đổi mật khẩu tại Google.")

    def save(self):
        self.hide()
        password = self.entry.get()
        if not password:
            self.note.configure(text="Hãy nhập mật khẩu hoặc chọn Tạo mới.")
            return
        self._commit(password)

    def remove(self):
        self.hide()
        if messagebox.askyesno("Xóa mật khẩu", "Xóa mật khẩu đã lưu trong MailDesk cho dòng này? "
                               "Mật khẩu trên Google vẫn giữ nguyên.", default="no", parent=self.win):
            self._commit(None)

    def _commit(self, password):
        try:
            self.store.set_password(self.row["id"], password, expected=self.row["updated_at"])
        except ValueError as exc:
            self.note.configure(text=str(exc))
        except sqlite3.Error:
            self.note.configure(text="Không lưu được mật khẩu. Hãy kiểm tra tệp dữ liệu.")
        else:
            self.changed = True
            self.win.destroy()
