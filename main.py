"""Khởi chạy MailDesk trên màn hình chính của Windows."""
import os
import sqlite3
import tkinter as tk
from tkinter import messagebox

from maildesk.store import Store, default_path
from maildesk.ui import Desk


def main():
    if os.name == "nt":
        import ctypes
        ctypes.windll.user32.SetProcessDPIAware()
    root = tk.Tk()

    def report_error(*_):
        messagebox.showerror("MailDesk", "Không hoàn tất được thao tác. Hãy tải lại bằng F5, "
                             "kiểm tra tệp và thử lại.", parent=root)

    root.report_callback_exception = report_error
    try:
        store = Store(default_path())
    except (OSError, sqlite3.Error, ValueError) as exc:
        info = str(exc) if isinstance(exc, ValueError) else (
            "Kiểm tra quyền ghi thư mục %LOCALAPPDATA%\\MailDesk, tệp dữ liệu và dung lượng ổ đĩa.")
        messagebox.showerror("Không mở được dữ liệu", info, parent=root)
        root.destroy()
        return 1
    try:
        Desk(root, store)
        root.mainloop()
    finally:
        store.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
