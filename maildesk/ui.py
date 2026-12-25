"""Cửa sổ quản lý và hỗ trợ đăng ký Gmail cá nhân."""
from contextlib import closing
import ctypes
import gc
from datetime import datetime
from hashlib import sha256
from pathlib import Path
import queue
import sqlite3
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk
import webbrowser

from .domain import (DONE, DRAFT, FAILED, PENDING, STATES, clean_name, gmail_address,
                     local_time, new_username, suggest)
from .importer import commit_preview, preview
from .password_dialog import MASK, PasswordDialog
from .report import export_confirmed, save_template
from .signup import BLOCKED, SIGNUP, SIGNUP_HELP, run_signup
from .store import Store
from .widgets import (COLORS, EDGE, INK, MUTED, NAVY, PAPER, WHITE,
                      Theme, details, review, run_task, signup_options)

ALL = "Tất cả"
SCOPE = ("Tất cả đã xác nhận", "Theo bộ lọc")
PAGE = 120
XLSX = [("Excel", "*.xlsx")]


class Desk:
    def __init__(self, root, store):
        self.root, self.store = root, store
        self.theme = t = Theme(root)
        p = t.px
        root.title("MailDesk   •   Quản lý Gmail cá nhân")
        sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
        width, height = min(p(1200), sw - p(38)), min(p(735), sh - p(92))
        root.geometry(f"{width}x{height}+{max(0, (sw - width)//2)}+{max(0, (sh - height)//2 - p(16))}")
        root.minsize(min(p(886), width), min(p(460), height))
        root.configure(bg=PAPER)
        self.busy = self.suspend = False
        self.page = 0
        self.editing = None
        self.password_clipboard = None
        self.cached = {}
        query, state, archived, selected = store.session()
        self.archived = archived
        self.name = tk.StringVar(root)
        self.user = tk.StringVar(root)
        self.query = tk.StringVar(root, query)
        self.state = tk.StringVar(root, state or ALL)
        self.scope = tk.StringVar(root, SCOPE[0])
        self.summary = tk.StringVar(root)
        initial = "Bấm Tạo Gmail để tự sinh tên và mật khẩu. Bạn tự xác minh và xem điều khoản trên Google."
        if store.backup_path:
            initial = "Đã nâng cấp và sao lưu dữ liệu cũ trong thư mục MailDesk trên máy."
        self.status = tk.StringVar(root, initial)
        self.margin = p(14 if t.compact else 20)
        self.gap = p(6 if t.compact else 10)
        self._header()
        self._fields()
        self._filters()
        self._list()
        self._actions()
        self._footer()
        self.query.trace_add("write", self._filter_change)
        self.state.trace_add("write", self._filter_change)
        self.scope.trace_add("write", lambda *_: self._update_scope())
        for key, action in (("<Control-f>", self.find), ("<Control-e>", self.export),
                            ("<Control-n>", self.start_new), ("<F5>", self.reload)):
            root.bind(key, lambda event, f=action: self.invoke(f))
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.refresh(selected)
        self.email_input.focus_set()

    def invoke(self, action):
        if self.busy:
            return "break"
        try:
            action()
        except (PermissionError, OSError):
            messagebox.showerror("Không truy cập được tệp", "Hãy đóng tệp trong Excel, kiểm tra quyền "
                                 "đọc/ghi hoặc chọn vị trí khác. Tệp cũ được giữ nguyên.", parent=self.root)
        except sqlite3.Error:
            messagebox.showerror("Không thể lưu dữ liệu", "Kiểm tra dung lượng ổ đĩa, quyền ghi và "
                                 "đóng cửa sổ MailDesk khác nếu có.", parent=self.root)
        except (ValueError, webbrowser.Error) as exc:
            messagebox.showerror("MailDesk", str(exc), parent=self.root)
        return "break"

    def button(self, box, title, action, style="Plain", **kw):
        btn = ttk.Button(box, style=style + ".TButton", text=title, width=kw.pop("width", 0),
                         command=lambda: self.invoke(action), **kw)
        btn.bind("<Return>", lambda _: btn.invoke() or "break")
        return btn

    def _header(self):
        t, p = self.theme, self.theme.px
        bar = tk.Frame(self.root, bg=NAVY, padx=self.margin, pady=p(9 if t.compact else 14))
        bar.pack(fill="x")
        icon = tk.Canvas(bar, bg=NAVY, width=p(36), height=p(30), highlightthickness=0)
        icon.pack(side="left", padx=(0, p(8)))
        icon.create_rectangle(p(1), p(4), p(33), p(26), fill="#62DDC8", outline="")
        icon.create_line(p(1), p(5), p(17), p(17), p(33), p(5), fill=NAVY, width=p(2))
        t.label(bar, "MailDesk", 23, True, WHITE).pack(side="left")
        self.subtitle = t.label(bar, "Gmail cá nhân", 14, False, "#C2D7EB")
        self.subtitle.pack(side="left", padx=p(16))
        tools = tk.Frame(bar, bg=NAVY)
        tools.pack(side="right")
        self.button(tools, "Tải mẫu", self.template, "Bar").pack(side="left")
        self.button(tools, "Nhập Excel", self.import_file, "Bar").pack(side="left", padx=p(7))
        ttk.Combobox(tools, values=SCOPE, textvariable=self.scope, width=19, state="readonly",
                     font=t.font(13)).pack(side="left", padx=(p(9), p(7)))
        self.export_button = self.button(tools, "Xuất Excel", self.export, "Main")
        self.export_button.pack(side="left")

        def fit(event):
            if event.width < p(975):
                self.subtitle.pack_forget()
            elif not self.subtitle.winfo_manager():
                self.subtitle.pack(side="left", padx=p(16))
        bar.bind("<Configure>", fit)

    def _fields(self):
        t, p = self.theme, self.theme.px
        panel = tk.Frame(self.root, bg=WHITE, highlightbackground=EDGE, highlightcolor=EDGE, highlightthickness=1,
                         padx=p(13), pady=p(7 if t.compact else 13))
        panel.pack(fill="x", padx=self.margin, pady=(self.gap, 0))
        t.label(panel, "Họ tên", 13, True).grid(row=0, column=0)
        self.name_input = ttk.Entry(panel, textvariable=self.name, width=10, font=t.font())
        self.name_input.grid(row=0, column=1, sticky="ew", padx=p(8))
        self.name_input.bind("<Return>", lambda _: self.invoke(self.propose))
        self.button(panel, "Gợi ý", self.propose, "Soft").grid(row=0, column=2)
        t.label(panel, "Tên Gmail", 13, True).grid(row=0, column=3, padx=(p(17), 0))
        self.email_input = ttk.Entry(panel, textvariable=self.user, width=14, font=t.font())
        self.email_input.grid(row=0, column=4, sticky="ew", padx=p(8))
        self.email_input.bind("<Return>", lambda _: self.invoke(self.add))
        self.save_button = self.button(panel, "+  Thêm dự kiến", self.add, "Soft")
        self.save_button.grid(row=0, column=5)
        self.cancel_button = self.button(panel, "Hủy", self.start_new)
        self.cancel_button.grid(row=0, column=6, padx=(p(6), 0))
        self.cancel_button.grid_remove()
        self.create_button = self.button(panel, "Tạo Gmail", self.create_gmail, "Main")
        self.create_button.grid(row=0, column=6, padx=(p(6), 0))
        panel.columnconfigure(1, weight=3)
        panel.columnconfigure(4, weight=4)

    def _filters(self):
        t, p = self.theme, self.theme.px
        line = tk.Frame(self.root, bg=PAPER)
        line.pack(fill="x", padx=self.margin, pady=(self.gap, 0))
        self.filters = {}
        for i, state in enumerate((ALL, *STATES)):
            btn = self.button(line, state, lambda value=state: self.state.set(value))
            btn.grid(column=i, row=0, sticky="ew", padx=(p(6) if i else 0, 0))
            line.columnconfigure(i, weight=1)
            self.filters[state] = btn
        tools = tk.Frame(self.root, bg=PAPER)
        tools.pack(fill="x", padx=self.margin, pady=self.gap)
        self.caption = t.label(tools, size=17, bold=True)
        self.caption.pack(side="left")
        t.label(tools, "Tìm tên, Gmail hoặc mã", 13, color=MUTED).pack(side="left", padx=(p(15), p(6)))
        self.search = ttk.Entry(tools, textvariable=self.query, width=10, font=t.font())
        self.search.pack(side="left", expand=True, fill="x")
        self.search.bind("<Return>", lambda _: self.invoke(self.focus_first))
        self.search.bind("<Escape>", lambda _: self.invoke(self.clear))
        self.button(tools, "Xóa lọc", self.clear).pack(side="left", padx=p(6))
        self.archive_view = self.button(tools, "Kho lưu trữ", self.toggle_archive)
        self.archive_view.pack(side="left")
        self.fill_btn = self.button(tools, "Tự điền", self.resume_signup, "Soft")
        self.fill_btn.pack(side="left", padx=(p(8), 0))
        self.delete_btn = self.button(tools, "Xóa dòng", self.delete, "Danger")
        self.delete_btn.pack(side="left", padx=(p(8), 0))

    def _list(self):
        t = self.theme
        self.table = tk.Frame(self.root, bg=WHITE, highlightthickness=1, highlightbackground=EDGE)
        self.table.pack(fill="both", expand=True, padx=self.margin)
        columns = (("id", "Mã", 60), ("name", "Họ tên", 130), ("draft", "Gmail dự kiến", 215),
                   ("actual", "Gmail thực tế", 215), ("password", "Mật khẩu", 110),
                   ("state", "Trạng thái", 155), ("time", "Cập nhật", 163))
        self.grid = t.table(self.table, columns, height=1)
        self.grid.column("password", stretch=False)
        for key, minimum in (("name", 120), ("draft", 195), ("actual", 195)):
            self.grid.column(key, minwidth=t.px(minimum))
        for state, color in COLORS.items():
            self.grid.tag_configure(state, foreground=INK if state == DRAFT else color)
        self.grid.bind("<<TreeviewSelect>>", self.enable)
        self.grid.bind("<Double-1>", lambda e: self.invoke(self.detail) if self.grid.identify_row(e.y) else None)
        for key, act in (("<Return>", self.detail), ("<Control-c>", self.copy),
                         ("<F2>", self.edit), ("<Delete>", self.delete)):
            self.grid.bind(key, lambda _, action=act: self.invoke(action))
        self.empty = t.label(self.table, size=14, color=MUTED, justify="center")

    def _actions(self):
        t, p = self.theme, self.theme.px
        row = tk.Frame(self.root, bg=PAPER)
        row.pack(fill="x", padx=self.margin, pady=self.gap)
        self.signup_btn = self.button(row, "Mở đăng ký Google", self.open_signup, "Chosen")
        self.confirm_btn = self.button(row, "Xác nhận", self.confirm, "Main")
        self.state_menu = tk.Menu(self.root, tearoff=False, font=t.font())
        self.state_btn = self.button(row, "Trạng thái ▾", self.choose_state)
        self.copy_btn = self.button(row, "Sao chép", self.copy)
        self.password_btn = self.button(row, "Mật khẩu", self.password, "Soft")
        self.edit_btn = self.button(row, "Sửa", self.edit)
        self.details_btn = self.button(row, "Chi tiết", self.detail)
        self.archive_btn = self.button(row, "Lưu trữ", self.archive)
        self.buttons = [self.signup_btn, self.confirm_btn, self.state_btn, self.copy_btn, self.password_btn,
                        self.edit_btn, self.details_btn, self.archive_btn]
        for i, btn in enumerate(self.buttons):
            btn.pack(side="left", padx=(p(5) if i else 0, 0))
        self.pages = tk.Frame(row, bg=PAPER)
        self.pages.pack(side="right")
        self.prev = self.button(self.pages, "‹", lambda: self.move(-1), width=2)
        self.prev.pack(side="left")
        self.pager = t.label(self.pages, size=12, color=MUTED)
        self.pager.pack(side="left", padx=p(5))
        self.next = self.button(self.pages, "›", lambda: self.move(1), width=2)
        self.next.pack(side="left")
        self.actions = row

    def _footer(self):
        t, p = self.theme, self.theme.px
        foot = tk.Frame(self.root, bg="#DFE9F2", padx=self.margin, pady=p(6))
        foot.pack(fill="x")
        t.label(foot, textvariable=self.summary, size=12, bold=True, color=INK).pack(side="right", padx=(p(8), 0))
        text = t.label(foot, textvariable=self.status, size=12, color="#38526C", anchor="w", justify="left")
        text.pack(side="left", fill="x", expand=True)
        foot.bind("<Configure>", lambda e: text.configure(wraplength=max(100, e.width - p(225))))

    def _criteria(self):
        return self.query.get(), None if self.state.get() == ALL else self.state.get(), self.archived

    def _filter_change(self, *_):
        if not self.suspend:
            self.page = 0
            self.invoke(self.refresh)

    def _set_filters(self, query="", state=ALL):
        self.suspend = True
        try:
            self.query.set(query)
            self.state.set(state)
            self.page = 0
        finally:
            self.suspend = False

    def clear(self):
        self._set_filters()
        self.refresh()

    def find(self):
        self.search.focus_set()
        self.search.select_range(0, "end")

    def focus_first(self):
        items = self.grid.get_children()
        if items:
            self.grid.focus_set()
            self.grid.selection_set(items[0])
            self.grid.focus(items[0])
            self.grid.see(items[0])

    def move(self, delta):
        self.page += delta
        self.refresh()
        self.focus_first()

    def toggle_archive(self):
        self.archived = not self.archived
        self.clear()
        self.status.set("Kho lưu trữ chỉ có trên máy. Khôi phục để đưa dòng về danh sách chính."
                        if self.archived else "Đang xem các dòng chưa lưu trữ.")

    def reload(self):
        sel = self.grid.selection()
        self.refresh(int(sel[0]) if sel else None)

    def refresh(self, focus=None):
        query, state, archived = self._criteria()
        counts = self.store.counts(query, archived)
        total = counts.get(state, 0) if state else sum(counts.values())
        if focus:
            pos = self.store.position(focus, query, state, archived)
            if pos is not None:
                self.page = pos // PAGE
        pages = max(1, (total + PAGE - 1) // PAGE)
        self.page = min(max(0, self.page), pages - 1)
        rows = self.store.rows(query, state, archived, limit=PAGE, offset=PAGE * self.page)
        self.cached = {r["id"]: r for r in rows}
        self.grid.delete(*self.grid.get_children())
        for n, r in enumerate(rows):
            tags = (r["state"], "alt") if n % 2 else (r["state"],)
            self.grid.insert("", "end", iid=str(r["id"]), tags=tags,
                             values=("  " + str(r["id"]), r["name"] or "—", r["proposed"] or "—",
                                     r["actual"] or "—", MASK if r["has_password"] else "Chưa lưu",
                                     r["state"], local_time(r["updated_at"], True)))
        if focus in self.cached:
            self.grid.selection_set(str(focus))
            self.grid.focus(str(focus))
            self.grid.see(str(focus))
        else:
            self.grid.yview_moveto(0)
        self.empty.place_forget()
        if not rows:
            if query or state:
                message = "Không tìm thấy kết quả. Hãy thử từ khóa khác hoặc xóa bộ lọc."
            elif archived:
                message = "Kho lưu trữ đang trống."
            else:
                message = "Chưa có địa chỉ\nBấm Tạo Gmail để bắt đầu hoặc Nhập Excel để thêm dự kiến."
            self.empty.configure(text=message)
            self.empty.place(relx=.5, rely=.56, anchor="center")
        self.caption.configure(text="Kho lưu trữ" if archived else "Danh sách")
        self.archive_view.configure(text="Về danh sách" if archived else "Kho lưu trữ")
        for i, (key, btn) in enumerate(self.filters.items()):
            count = counts.get(key, 0) if key != ALL else sum(counts.values())
            btn.configure(text=f"{key}   {count}", style="Chosen.TButton" if key == self.state.get()
                          else f"State{i}.TButton")
        self.pager.configure(text=f"{self.page + 1}/{pages}")
        self.prev.configure(state="normal" if self.page else "disabled")
        self.next.configure(state="normal" if self.page + 1 < pages else "disabled")
        if pages > 1:
            self.pages.pack(side="right")
        else:
            self.pages.pack_forget()
        self.summary.set(f"{total} dòng   •   Giờ máy")
        self._update_scope()
        self.enable()

    def _export_criteria(self):
        return self._criteria() if self.scope.get() == SCOPE[1] else ("", None, False)

    def _update_scope(self):
        query, state, archived = self._export_criteria()
        n = 0 if archived or state not in (None, DONE) else self.store.counts(query).get(DONE, 0)
        self.export_button.configure(text=f"Xuất Excel ({n})")
        return n

    def selected(self):
        sel = self.grid.selection()
        if not sel or int(sel[0]) not in self.cached:
            raise ValueError("Hãy chọn một địa chỉ.")
        return int(sel[0])

    def enable(self, *_):
        sel = self.grid.selection()
        row = self.cached.get(int(sel[0])) if sel else None
        active = row and not self.archived
        draft = active and row["state"] != DONE
        allowed = (draft and row["proposed"], draft, active, row and row["address"], active and row["address"],
                   draft, row, row)
        for btn, ok in zip(self.buttons, allowed):
            btn.configure(state="normal" if ok else "disabled")
        self.delete_btn.configure(state="normal" if row else "disabled")
        self.fill_btn.configure(state="normal" if draft and row["proposed"] and row["has_password"]
                                else "disabled")
        self.archive_btn.configure(text="Khôi phục" if self.archived else "Lưu trữ")
        self.state_btn.configure(text="Đặt lại" if active and row["state"] == DONE else "Trạng thái ▾")

    def propose(self):
        name = clean_name(self.name.get())
        proposed = suggest(name)
        used = self.store.keys()
        if len(proposed) < 6 or proposed in used or proposed in ("postmaster", self.user.get()):
            proposed = new_username(name, used)
        self.user.set(proposed)
        self.email_input.focus_set()
        self.email_input.icursor("end")
        self.status.set("Có thể sửa gợi ý. Chỉ Google mới kiểm tra tên còn trống khi bạn đăng ký.")

    def start_new(self):
        self.editing = None
        self.name.set("")
        self.user.set("")
        self.save_button.configure(text="+  Thêm dự kiến")
        self.create_button.grid()
        self.cancel_button.grid_remove()
        self.email_input.focus_set()
        self.status.set("Nhập tên hoặc địa chỉ @gmail.com để thêm dự kiến trên máy.")

    def edit(self):
        row = self.cached[self.selected()]
        if row["state"] == DONE or self.archived:
            raise ValueError("Chỉ sửa dự kiến chưa xác nhận trong danh sách chính.")
        self.editing = row
        self.name.set(row["name"])
        self.user.set(row["proposed"] or "")
        self.email_input.focus_set()
        self.email_input.select_range(0, "end")
        self.save_button.configure(text=f"Lưu #{row['id']}")
        self.create_button.grid_remove()
        self.cancel_button.grid()
        self.status.set(f"Đang sửa dự kiến #{row['id']} trên máy. Nhấn Enter để lưu hoặc chọn Hủy.")

    def add(self):
        if self.editing:
            idx = self.editing["id"]
            self.store.edit(idx, self.user.get(), self.name.get(), expected=self.editing["updated_at"])
        else:
            idx = self.store.add(self.user.get(), self.name.get())
        self.start_new()
        self.archived = False
        self._set_filters()
        self.refresh(idx)
        self.status.set(f"Đã lưu dự kiến #{idx}. Bấm Mật khẩu để xem rồi chọn Mở đăng ký Google.")

    def _clear_password_clipboard(self):
        if self.password_clipboard is not None:
            owner, digest, timer = self.password_clipboard
            self.password_clipboard = None
            self.root.after_cancel(timer)
            # Tk có thể thay nội dung mà vẫn giữ quyền sở hữu clipboard.
            if owner and ctypes.windll.user32.GetClipboardOwner() == owner:
                try:
                    if sha256(self.root.clipboard_get().encode()).digest() == digest:
                        self.root.clipboard_clear()
                except tk.TclError:
                    pass

    def _copy_password(self, password):
        self._clear_password_clipboard()
        self.root.clipboard_clear()
        self.root.clipboard_append(password)
        owner = ctypes.windll.user32.GetClipboardOwner()
        timer = self.root.after(30000, self._clear_password_clipboard)
        self.password_clipboard = (owner, sha256(password.encode()).digest(), timer)

    def password(self):
        idx = self.selected()
        row = self.store.get(idx)
        if row["archived"] or not row["address"] or row["updated_at"] != self.cached[idx]["updated_at"]:
            raise ValueError("Hãy nhấn F5 và chọn tài khoản trong danh sách chính.")
        if self.editing and self.editing["id"] == idx:
            raise ValueError("Hãy lưu hoặc hủy chỉnh sửa trước khi mở mật khẩu.")
        dialog = PasswordDialog(self.root, self.theme, row, self.store, self._copy_password)
        self.root.wait_window(dialog.win)
        if dialog.changed:
            self.refresh(idx)
            self.status.set("Đã cập nhật mật khẩu trong MailDesk. Mật khẩu trên Google vẫn giữ nguyên.")

    def copy(self):
        address = self.cached[self.selected()]["address"]
        if not address:
            raise ValueError("Dòng này chưa có địa chỉ. Hãy sửa dự kiến trước.")
        self.root.clipboard_clear()
        self.root.clipboard_append(address)
        self.status.set("Đã sao chép địa chỉ vào bộ nhớ tạm.")

    def detail(self):
        idx = self.selected()
        details(self.root, self.theme, self.store.get(idx), self.store.history(idx))

    def archive(self):
        idx = self.selected()
        self.store.archive(idx, not self.archived, expected=self.cached[idx]["updated_at"])
        if self.editing and self.editing["id"] == idx:
            self.start_new()
        self.refresh()
        verb = "khôi phục" if self.archived else "lưu trữ"
        self.status.set(f"Đã {verb} dòng #{idx} trên máy. Tài khoản Google không thay đổi.")

    def delete(self):
        idx = self.selected()
        row = self.cached[idx]
        if not messagebox.askyesno(
                "Xóa dòng khỏi MailDesk?",
                f"#{idx}   {row['address'] or row['name']}\n\n"
                "Xóa vĩnh viễn dòng này, mật khẩu và lịch sử trong sổ? "
                "Bạn không thể khôi phục từ kho lưu trữ.\n\n"
                "Tài khoản Google, bản sao lưu và tệp Excel đã xuất vẫn giữ nguyên.",
                default="no", icon="warning", parent=self.root):
            return
        self.store.delete(idx, expected=row["updated_at"])
        self._clear_password_clipboard()
        if self.editing and self.editing["id"] == idx:
            self.start_new()
        self.refresh()
        self.status.set(f"Đã xóa dòng #{idx} khỏi MailDesk. Tài khoản Google vẫn giữ nguyên.")

    def create_gmail(self):
        if self.editing:
            raise ValueError("Hãy lưu hoặc hủy chỉnh sửa trước khi tạo Gmail.")
        name = clean_name(self.name.get())
        raw = self.user.get().strip() or new_username(name, self.store.keys())
        address, key = gmail_address(raw)
        if key == "postmaster":
            raise ValueError("Google đã dành riêng tên này. Hãy bấm Gợi ý để chọn tên khác.")
        self.user.set(address.split("@")[0])
        options = signup_options(self.root, self.theme, name, address)
        if options is None:
            return
        self.add()
        self._begin_signup(self.cached[self.selected()], options)

    def resume_signup(self):
        if self.editing:
            raise ValueError("Hãy lưu hoặc hủy chỉnh sửa trước khi tiếp tục.")
        row = self._signup_row()
        if not row["has_password"]:
            raise ValueError("Hãy lưu mật khẩu trước khi tự điền.")
        options = signup_options(self.root, self.theme, row["name"], row["proposed"], saved=True)
        if options is not None:
            self._begin_signup(row, options)

    def _begin_signup(self, row, options):
        automatic, profile = options
        if not automatic:
            self.open_signup()
            return
        idx = row["id"]
        password = self.store.read_password(idx, expected=row["updated_at"])
        self.busy = True
        try:
            error = self._signup_window(row, password, profile)
        finally:
            self.busy = False
        self.status.set(f"Dòng #{idx} vẫn chưa xác nhận. Chỉ bấm Xác nhận sau khi vào được Gmail.")
        if error == BLOCKED:
            self.status.set(f"Google từ chối đăng ký. Đã giữ dòng #{idx} và dừng tự điền.")
            if messagebox.askyesno(
                    "Google từ chối đăng ký",
                    f"MailDesk đã giữ dòng #{idx} và mật khẩu trên máy. "
                    "Địa chỉ này chưa được xác nhận.\n\n"
                    "Thông báo của Google không cho biết chính xác nguyên nhân. "
                    "Nếu đăng ký thủ công cũng bị từ chối, hãy dừng thử lại và xem mục "
                    "trợ giúp về tạo tài khoản.\n\nMở hướng dẫn của Google?",
                    default="no", parent=self.root):
                if not webbrowser.open(SIGNUP_HELP, new=2):
                    raise ValueError("Không mở được hướng dẫn. Truy cập " + SIGNUP_HELP)
            return
        if error:
            raise ValueError(error)

    def _signup_window(self, row, password, profile):
        gc.collect()
        t, p = self.theme, self.theme.px
        win = t.modal(self.root, "Đăng ký Gmail", 550, 345)
        box = tk.Frame(win, bg=WHITE, padx=p(20), pady=p(16))
        box.pack(fill="both", expand=True)
        status = tk.StringVar(win, "Đang mở trình duyệt…")
        t.label(box, row["proposed"], 18, True, NAVY).pack(anchor="w")
        t.label(box, textvariable=status, color=INK, wraplength=p(480),
                justify="left").pack(anchor="w", pady=p(12))
        guidance = t.label(box, "Nếu Google đề xuất địa chỉ, chọn tạo địa chỉ riêng để dùng tên ở trên. "
                "Khi hoàn tất, ghi nhớ Gmail thực tế và đóng cửa sổ đăng ký. "
                "Sau đó bấm Xác nhận trong MailDesk. Đóng cửa sổ sẽ kết thúc phiên tạm.",
                13, color=MUTED, wraplength=p(480), justify="left")
        guidance.pack(anchor="w")
        stop = threading.Event()
        updates = queue.SimpleQueue()

        def cancel(*_):
            stop.set()
            status.set("Đang đóng trình duyệt…")
            finish.configure(state="disabled")

        def copy_password():
            self._copy_password(password)
            status.set("Đã sao chép. Lịch sử clipboard có thể giữ lại mật khẩu.")

        actions = tk.Frame(box, bg=WHITE)
        actions.pack(side="bottom", fill="x")
        copy_btn = ttk.Button(actions, text="Sao chép mật khẩu", style="Soft.TButton",
                              command=copy_password)
        copy_btn.pack(side="left")
        finish = ttk.Button(actions, text="Đóng phiên đăng ký", style="Chosen.TButton", command=cancel)
        finish.pack(side="right")
        win.protocol("WM_DELETE_WINDOW", cancel)
        win.bind("<Escape>", cancel)

        def worker():
            error = run_signup(row["name"], row["proposed"], password, stop,
                               lambda text: updates.put((False, text)), profile)
            updates.put((True, error))

        def poll():
            while not updates.empty():
                done, text = updates.get()
                if done:
                    result.append(text)
                    win.destroy()
                    return
                if not stop.is_set():
                    status.set(text)
                    if text == BLOCKED:
                        guidance.configure(text="MailDesk sẽ không gửi lại yêu cầu. "
                                           "Sau khi đóng phiên, bạn có thể xem hướng dẫn của Google.")
                        copy_btn.pack_forget()
                        win.lift()
            win.after(100, poll)

        result = []
        thread = threading.Thread(target=worker, name="MailDesk-Signup")
        thread.start()
        win.after(100, poll)
        self.root.wait_window(win)
        thread.join()
        return result[0]

    def _signup_row(self):
        idx = self.selected()
        row = self.store.get(idx)
        if row["updated_at"] != self.cached[idx]["updated_at"]:
            self.refresh(idx)
            raise ValueError("Dòng đã thay đổi. Hãy kiểm tra lại tài khoản trước khi đăng ký.")
        if self.archived or row["archived"] or row["state"] == DONE or not row["proposed"]:
            raise ValueError("Chọn một dự kiến chưa xác nhận trong danh sách chính.")
        return row

    def open_signup(self):
        self._signup_row()
        if not webbrowser.open(SIGNUP, new=2):
            raise ValueError("Không mở được trình duyệt. Truy cập " + SIGNUP)
        self.status.set("Bạn tự đăng ký trong trình duyệt. Chỉ xác nhận sau khi vào được Gmail.")

    def choose_state(self):
        row = self.cached[self.selected()]
        if row["state"] == DONE:
            self.change(DRAFT)
            return
        menu = self.state_menu
        menu.delete(0, "end")
        for target in (DRAFT, PENDING, FAILED):
            menu.add_command(label=target, state="disabled" if target == row["state"] else "normal",
                             command=lambda s=target: self.invoke(lambda: self.change(s)))
        b = self.state_btn
        menu.update_idletasks()
        menu.tk_popup(b.winfo_rootx(), b.winfo_rooty() - menu.winfo_reqheight())

    def change(self, state):
        idx = self.selected()
        row = self.cached[idx]
        if state == DONE:
            raise ValueError("Hãy dùng nút Xác nhận để nhập Gmail thực tế.")
        if row["state"] == DONE:
            warning = ("Xóa Gmail thực tế, mật khẩu đã lưu và thời điểm xác nhận trên máy? Dòng sẽ không còn "
                       "trong các lần xuất tiếp theo. Tài khoản Google không thay đổi.")
            if not row["proposed"]:
                warning += "\nDòng cũ không có tên dự kiến. Bạn sẽ cần nhập lại tên."
            if not messagebox.askyesno("Đặt lại dự kiến", warning, default="no", parent=self.root):
                return
        updated = self.store.update(idx, state, expected=row["updated_at"])
        if (self.editing and self.editing["id"] == idx
                and self.editing["updated_at"] == row["updated_at"]):
            self.editing = updated
        self.refresh(idx)
        self.status.set(f"Đã đổi trạng thái dòng #{idx} thành “{state}” trên máy.")

    def confirm(self):
        idx = self.selected()
        row = self.cached[idx]
        if self.archived or row["state"] == DONE:
            raise ValueError("Chọn một dòng chưa xác nhận trong danh sách chính.")
        raw = simpledialog.askstring("Xác nhận thủ công",
            f"Dự kiến    {row['proposed'] or 'Chưa có tên'}\n\n"
            "Chỉ nhập Gmail thực tế. Mật khẩu đã lưu sẽ được giữ lại.\n"
            "Nhấn OK để xác nhận bạn đã vào được hộp thư này.", parent=self.root)
        if raw is None:
            return
        self.store.update(idx, DONE, raw, expected=row["updated_at"])
        if self.editing and self.editing["id"] == idx:
            self.start_new()
        self.refresh(idx)
        self.status.set(f"Đã xác nhận dòng #{idx}. Nếu bạn dùng mật khẩu khác, chọn Mật khẩu → Nhập khác.")

    def _task(self, title, job):
        if self.busy:
            raise ValueError("Một tác vụ Excel đang chạy.")
        self.busy = True
        self.status.set(title)
        try:
            return run_task(self.root, self.theme, title, job)
        finally:
            self.busy = False
            self.status.set("Sẵn sàng.")

    def _with_store(self, title, job):
        path = self.store.path

        def work():
            with closing(Store(path)) as db:
                return job(db)
        return self._task(title, work)

    def _save_path(self, title, name):
        path = filedialog.asksaveasfilename(parent=self.root, title=title, defaultextension=".xlsx",
                                            filetypes=XLSX, initialfile=name, confirmoverwrite=False)
        if not path:
            return None
        if Path(path).exists() and not messagebox.askyesno(
                "Xác nhận ghi đè", "Thay thế tệp Excel đã chọn? Dữ liệu cũ trong tệp sẽ bị thay thế.",
                parent=self.root, default="no"):
            return None
        return path

    def template(self):
        path = self._save_path("Lưu mẫu nhập dự kiến", "MailDesk_Mau.xlsx")
        if path:
            self._task("Đang tạo mẫu Excel…", lambda: save_template(path))
            self.status.set("Đã lưu mẫu trống. Điền HoTen và/hoặc EmailDuKien rồi chọn Nhập Excel.")

    def import_file(self):
        path = filedialog.askopenfilename(parent=self.root, title="Chọn tệp dự kiến", filetypes=XLSX)
        if not path:
            return
        rows = self._with_store("Đang kiểm tra tệp Excel…", lambda db: preview(path, db.keys()))
        if not review(self.root, self.theme, rows):
            self.status.set("Đã hủy nhập. Dữ liệu trong sổ vẫn nguyên vẹn.")
            return
        ids = self._with_store("Đang lưu dự kiến…", lambda db: commit_preview(db, rows))
        self.archived = False
        self._set_filters()
        self.refresh(ids[-1] if ids else None)
        self.status.set(f"Đã nhập {len(ids)} dự kiến. Bỏ qua {len(rows) - len(ids)} dòng trùng hoặc lỗi.")

    def export(self):
        count = self._update_scope()
        if not count:
            raise ValueError("Chưa có địa chỉ đã xác nhận, chưa lưu trữ trong phạm vi đã chọn.")
        criteria = self._export_criteria()
        title = f"Xuất {count} địa chỉ đã xác nhận • {self.scope.get()} • Không gồm kho lưu trữ"
        path = self._save_path(title, datetime.now().strftime("MailDesk_%Y%m%d_%H%M%S.xlsx"))
        if path:
            total = self._with_store("Đang ghi báo cáo Excel…",
                                     lambda db: export_confirmed(db, path, *criteria))
            self.status.set(f"Đã xuất {total} địa chỉ thực tế đã xác nhận. Hãy bảo vệ tệp Excel chứa dữ liệu cá nhân.")

    def close(self):
        if self.busy:
            return
        sel = self.grid.selection()
        try:
            self.store.save_session(*self._criteria(), int(sel[0]) if sel else None)
        except sqlite3.Error:
            if not messagebox.askyesno("Không lưu được bộ lọc", "Vẫn thoát MailDesk? Các dòng đã lưu không bị mất.",
                                       parent=self.root, default="no"):
                return
        self._clear_password_clipboard()
        self.root.destroy()
