"""Thành phần Tk dùng chung và hộp thoại có điều hướng bàn phím."""
from collections import Counter
import gc
import queue
import threading
import tkinter as tk
from tkinter import messagebox, ttk

from .domain import DONE, DRAFT, FAILED, PENDING, local_time
from .importer import VALID, DUPLICATE, INVALID
from .signup import GENDERS, profile_fields

NAVY = "#112C49"
PAPER = "#EEF3F8"
INK = "#162F49"
MUTED = "#4A627D"
EDGE = "#D4E0EB"
TEAL = "#007566"
WHITE = "#FFFFFF"
BLUE = "#205DA5"
AMBER = "#8E4E08"
RED = "#A33144"
COLORS = {DRAFT: BLUE, PENDING: AMBER, DONE: TEAL, FAILED: RED}
FONT = "Segoe UI"


class Theme:
    def __init__(self, root):
        self.scale = max(1, min(2, root.winfo_fpixels("1i") / 96))
        self.compact = root.winfo_screenheight() / self.scale < 640
        p = self.px
        root.option_add("*Font", self.font())
        root.option_add("*TCombobox*Listbox.font", self.font())
        s = ttk.Style(root)
        s.theme_use("clam")
        s.configure(".", font=self.font(), foreground=INK, background=PAPER)
        s.configure("TButton", anchor="center", padding=(p(10), p(5 if self.compact else 7)),
                    font=self.font(13, True), borderwidth=1, focuscolor=BLUE)
        self.button_style(s, "Plain", WHITE, INK, "#E3EDF7", EDGE)
        self.button_style(s, "Main", TEAL, WHITE, "#00584D", TEAL)
        self.button_style(s, "Bar", "#254666", WHITE, "#33597D", "#40617F")
        self.button_style(s, "Chosen", NAVY, WHITE, "#1D4268", NAVY)
        self.button_style(s, "Soft", "#E2F4F0", "#005F55", "#CFECE5", "#BCDFD7")
        self.button_style(s, "Danger", "#FFF5F5", RED, "#FFE4E4", "#E6BBBB")
        for i, color in enumerate((INK, *COLORS.values())):
            self.button_style(s, f"State{i}", WHITE, color, "#E3EDF7", EDGE)
        for key in ("TEntry", "TCombobox"):
            s.configure(key, padding=(p(9), p(6)), borderwidth=1, fieldbackground=WHITE,
                        bordercolor=EDGE, lightcolor=WHITE, darkcolor=WHITE, arrowsize=p(14))
            s.map(key, bordercolor=[("focus", BLUE)], fieldbackground=[("readonly", WHITE)],
                  foreground=[("readonly", INK)])
        s.configure("Treeview", rowheight=p(33 if self.compact else 38), font=self.font(),
                    foreground=INK, fieldbackground=WHITE, background=WHITE, borderwidth=0)
        s.configure("Treeview.Heading", padding=(p(7), p(8)), background="#E4EDF6",
                    font=self.font(13, True), foreground="#35506C", relief="flat", borderwidth=0)
        s.map("Treeview", background=[("selected", "#23568A")], foreground=[("selected", WHITE)])
        s.configure("TScrollbar", arrowsize=p(13), background="#C8D8E6", troughcolor="#F2F6FA")

    @staticmethod
    def button_style(style, key, bg, fg, hover, line):
        name = key + ".TButton"
        style.configure(name, background=bg, foreground=fg, bordercolor=line, lightcolor=bg,
                        darkcolor=bg, focuscolor=fg, relief="flat")
        style.map(name, background=[("disabled", "#E9EFF4"), ("active", hover)],
                  foreground=[("disabled", "#687D91")],
                  bordercolor=[("disabled", EDGE), ("focus", "#5298C8")])

    def px(self, x):
        return round(x * self.scale)

    def font(self, size=14, bold=False):
        return (FONT, -self.px(size), "bold" if bold else "normal")

    def label(self, parent, title="", size=14, bold=False, color=INK, **kw):
        return tk.Label(parent, text=title, bg=parent.cget("background"), fg=color,
                        font=self.font(size, bold), bd=0, **kw)

    def modal(self, parent, title, width, height):
        win = tk.Toplevel(parent, bg=WHITE)
        win.withdraw()
        win.title(title)
        win.transient(parent)
        w = min(self.px(width), parent.winfo_screenwidth() - 44)
        h = min(self.px(height), parent.winfo_screenheight() - self.px(85))
        x = max(0, min(parent.winfo_screenwidth() - w, parent.winfo_rootx() + (parent.winfo_width() - w) // 2))
        y = max(30, min(parent.winfo_screenheight() - h - 48, parent.winfo_rooty() + (parent.winfo_height() - h) // 2))
        win.geometry(f"{w}x{h}+{x}+{y}")
        win.minsize(min(w, self.px(530)), min(h, self.px(310)))
        win.bind("<Escape>", lambda _: win.destroy())
        win.deiconify()
        win.grab_set()
        return win

    def table(self, parent, columns, height=5):
        box = tk.Frame(parent, bg=WHITE)
        box.pack(fill="both", expand=True)
        grid = ttk.Treeview(box, columns=tuple(k for k, _, _ in columns),
                            show="headings", selectmode="browse", height=height)
        for key, label, width in columns:
            grid.heading(key, text=label, anchor="w")
            grid.column(key, width=self.px(width), minwidth=self.px(min(width, 70)),
                        stretch=key not in ("id", "state", "time", "line"), anchor="w")
        yscroll = ttk.Scrollbar(box, orient="vertical", command=grid.yview, takefocus=False)
        xscroll = ttk.Scrollbar(box, orient="horizontal", command=grid.xview, takefocus=False)

        def scroll(left, right):
            xscroll.set(left, right)
            if float(left) <= 0 and float(right) >= 1:
                xscroll.grid_remove()
            else:
                xscroll.grid()

        grid.configure(yscrollcommand=yscroll.set, xscrollcommand=scroll)
        grid.grid(row=0, column=0, sticky="nsew")
        yscroll.grid(row=0, column=1, sticky="ns")
        xscroll.grid(row=1, column=0, sticky="ew")
        box.rowconfigure(0, weight=1)
        box.columnconfigure(0, weight=1)
        grid.tag_configure("alt", background="#F5F9FD")
        return grid


def _check_result(root, result, finished):
    if result.empty():
        root.after(35, _check_result, root, result, finished)
    else:
        finished.set(True)


def signup_options(root, theme, name, address, *, saved=False):
    """None khi hủy, hoặc (dùng tự điền, thông tin của riêng phiên này)."""
    p = theme.px
    win = theme.modal(root, "Tạo Gmail cá nhân", 555, 390)
    panel = tk.Frame(win, bg=WHITE, padx=p(18), pady=p(15))
    panel.pack(fill="both", expand=True)
    theme.label(panel, address, 17, True, NAVY).pack(anchor="w")
    action = "Dùng mật khẩu đã lưu của dòng này." if saved else "Lưu dự kiến và mật khẩu mới trên máy."
    theme.label(panel, f"{name or 'Nhập họ tên trên Google'}\n{action}", 13, color=INK,
                wraplength=p(475), justify="left").pack(anchor="w", pady=p(8))
    theme.label(panel, "Tùy chọn cho phiên tự điền", 14, True).pack(anchor="w")
    fields = tk.Frame(panel, bg=WHITE)
    fields.pack(fill="x", pady=p(5))
    theme.label(fields, "Ngày sinh (ngày/tháng/năm)", 12, color=MUTED).grid(row=0, column=0, sticky="w")
    theme.label(fields, "Giới tính", 12, color=MUTED).grid(row=0, column=1, sticky="w")
    birthday = ttk.Entry(fields, width=21)
    birthday.grid(row=1, column=0, sticky="ew", padx=(0, p(12)))
    gender = ttk.Combobox(fields, state="readonly", width=21, values=("", *GENDERS))
    gender.grid(row=1, column=1, sticky="ew")
    fields.columnconfigure((0, 1), weight=1)
    theme.label(panel, "Ngày sinh và giới tính không lưu vào sổ. Chọn Tự điền để điền thông tin "
                "và mật khẩu trên Google qua Chrome hoặc Edge. Một số bước sẽ tự bấm Tiếp theo. "
                "Bạn tự xác minh và xem điều khoản. Google quyết định việc tạo tài khoản.",
                13, color=MUTED, wraplength=p(480), justify="left").pack(anchor="w", pady=p(8))
    result = None

    def choose(automatic):
        nonlocal result
        try:
            profile = profile_fields(birthday.get(), gender.get()) if automatic else {}
        except ValueError as exc:
            messagebox.showerror("Ngày sinh", str(exc), parent=win)
            birthday.focus_set()
            return
        result = automatic, profile
        win.destroy()

    buttons = tk.Frame(panel, bg=WHITE)
    buttons.pack(side="bottom", fill="x")
    ttk.Button(buttons, text="Hủy", command=win.destroy).pack(side="left")
    ttk.Button(buttons, text="Tự điền", style="Main.TButton",
               command=lambda: choose(True)).pack(side="right")
    ttk.Button(buttons, text="Mở thủ công", style="Soft.TButton",
               command=lambda: choose(False)).pack(side="right", padx=p(8))
    root.wait_window(win)
    return result


def run_task(root, theme, title, job):
    """Chờ qua hàng đợi, giữ vòng lặp xử lý sự kiện trên luồng Tk."""
    # Dọn các hộp thoại cũ trên luồng Tk trước khi luồng Excel cấp phát bộ nhớ.
    gc.collect()
    result = queue.Queue(maxsize=1)
    finished = tk.BooleanVar(root, False)
    previous = root.focus_get()
    win = theme.modal(root, "MailDesk", 410, 118)
    win.resizable(False, False)
    win.protocol("WM_DELETE_WINDOW", lambda: None)
    win.unbind("<Escape>")
    theme.label(win, title, 15, True).pack(pady=theme.px(19))
    bar = ttk.Progressbar(win, mode="indeterminate")
    bar.pack(fill="x", padx=theme.px(24))
    bar.start(12)

    def worker():
        try:
            result.put((True, job()))
        except Exception as exc:
            result.put((False, exc))

    thread = threading.Thread(target=worker, name="MailDesk-Excel")
    try:
        thread.start()
        root.after(35, _check_result, root, result, finished)
        root.wait_variable(finished)
        thread.join()
        ok, value = result.get_nowait()
    finally:
        bar.stop()
        win.destroy()
        if previous and previous.winfo_exists():
            previous.focus_set()
    if not ok:
        raise value
    return value


def review(parent, theme, rows):
    p = theme.px
    totals = Counter(r.status for r in rows)
    win = theme.modal(parent, "Xem trước danh sách", 930, 510)
    panel = tk.Frame(win, bg=WHITE, padx=p(18), pady=p(14))
    panel.pack(fill="both", expand=True)
    theme.label(panel, "Kiểm tra trước khi nhập", 19, True).pack(anchor="w")
    theme.label(panel, f"{totals[VALID]} hợp lệ    •    {totals[DUPLICATE]} trùng    •    "
                f"{totals[INVALID]} lỗi     |     Chỉ nhập dòng hợp lệ dưới dạng dự kiến.",
                color=MUTED).pack(anchor="w", pady=p(9))
    foot = tk.Frame(panel, bg=WHITE)
    foot.pack(side="bottom", fill="x", pady=(p(12), 0))
    accepted = False

    def accept():
        nonlocal accepted
        accepted = True
        win.destroy()

    ttk.Button(foot, text=f"Nhập {totals[VALID]} dòng", style="Main.TButton", command=accept,
               state="normal" if totals[VALID] else "disabled").pack(side="right")
    cancel = ttk.Button(foot, text="Hủy", command=win.destroy, style="Plain.TButton")
    cancel.pack(side="right", padx=p(8))
    grid = theme.table(panel, (("line", "Dòng", 65), ("name", "Họ tên", 155), ("mail", "Địa chỉ", 215),
                               ("state", "Kết quả", 95), ("note", "Chi tiết", 340)))
    for status, color in ((VALID, TEAL), (INVALID, RED), (DUPLICATE, AMBER)):
        grid.tag_configure(status, foreground=color)
    page = 0
    size = 150
    page_text = tk.StringVar(win)
    left = ttk.Button(foot, text="‹", width=3, style="Plain.TButton", command=lambda: show(page - 1))
    left.pack(side="left")
    theme.label(foot, textvariable=page_text).pack(side="left", padx=p(6))
    right = ttk.Button(foot, text="›", width=3, style="Plain.TButton", command=lambda: show(page + 1))
    right.pack(side="left")

    def show(n):
        nonlocal page
        page = n
        grid.delete(*grid.get_children())
        for r in rows[n * size:(n + 1) * size]:
            grid.insert("", "end", values=(r.line, r.name, r.address, r.status, r.reason), tags=(r.status,))
        page_text.set(f"{page + 1} / {(len(rows) - 1) // size + 1}")
        left.configure(state="normal" if page else "disabled")
        right.configure(state="normal" if (page + 1) * size < len(rows) else "disabled")
        grid.yview_moveto(0)

    show(0)
    cancel.focus_set()
    parent.wait_window(win)
    return accepted


def details(parent, theme, row, events):
    p = theme.px
    win = theme.modal(parent, "Thông tin và lịch sử", 780, 484)
    panel = tk.Frame(win, bg=WHITE, padx=p(20), pady=p(16))
    panel.pack(fill="both", expand=True)
    theme.label(panel, f"#{row['id']}    {row['state']}", 19, True, COLORS[row["state"]]).pack(anchor="w")
    for field, value in (("Họ tên", row["name"]), ("Dự kiến", row["proposed"]),
                         ("Thực tế", row["actual"]), ("Ngày tạo", local_time(row["created_at"])),
                         ("Cập nhật", local_time(row["updated_at"])), ("Xác nhận", local_time(row["confirmed_at"]))):
        line = tk.Frame(panel, bg=WHITE)
        line.pack(fill="x", pady=p(2))
        theme.label(line, field, 13, True, MUTED, width=13, anchor="w").pack(side="left")
        text = tk.Entry(line, relief="flat", font=theme.font(), readonlybackground=WHITE, fg=INK)
        text.insert(0, value or "—")
        text.configure(state="readonly")
        text.pack(side="left", fill="x", expand=True)
    theme.label(panel, "Lịch sử trên máy", 15, True).pack(anchor="w", pady=p(8))
    grid = theme.table(panel, (("time", "Giờ máy", 190), ("event", "Thao tác", 175),
                               ("prev", "Trước", 170), ("new", "Sau", 170)))
    for e in events:
        grid.insert("", "end", values=(local_time(e["changed_at"], True), e["event"],
                                       e["previous"] or "—", e["state"]))
    grid.focus_set()
    parent.wait_window(win)
