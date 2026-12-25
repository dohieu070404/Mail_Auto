"""Mã hóa mật khẩu bằng DPAPI của người dùng Windows hiện tại."""
import ctypes as ct
import os
import secrets
import string


def generate_password():
    groups = (string.ascii_lowercase, string.ascii_uppercase, string.digits, "!@#$%&*+-_?")
    alphabet = "".join(groups)
    while True:
        password = "".join(secrets.choice(alphabet) for _ in range(20))
        if all(any(c in group for c in password) for group in groups):
            return password


class _Blob(ct.Structure):
    _fields_ = [("size", ct.c_uint32), ("data", ct.c_void_p)]


def _dpapi(data, context, *, decrypt):
    if os.name != "nt":
        raise ValueError("Chỉ có thể lưu và xem mật khẩu trên Windows.")
    # Không dùng CRYPTPROTECT_LOCAL_MACHINE. Khóa phụ gắn dữ liệu với đúng dòng Gmail.
    crypt = ct.WinDLL("crypt32", use_last_error=True)
    transform = crypt.CryptUnprotectData if decrypt else crypt.CryptProtectData
    ptr = ct.POINTER(_Blob)
    transform.argtypes = [ptr, ct.c_void_p, ptr, ct.c_void_p, ct.c_void_p, ct.c_uint32, ptr]
    transform.restype = ct.c_int
    release = ct.WinDLL("kernel32").LocalFree
    release.argtypes = [ct.c_void_p]
    release.restype = ct.c_void_p
    source = ct.create_string_buffer(data)
    extra = ct.create_string_buffer(context)
    payload = _Blob(len(data), ct.addressof(source))
    entropy = _Blob(len(context), ct.addressof(extra))
    result = _Blob()
    try:
        ui_forbidden = 0x1
        if not transform(ct.byref(payload), None, ct.byref(entropy), None, None,
                         ui_forbidden, ct.byref(result)):
            if decrypt:
                raise ValueError("Không mở được mật khẩu. Hãy kiểm tra máy và tài khoản Windows đã lưu.")
            raise ValueError("Windows không mã hóa được mật khẩu. Chưa lưu thay đổi.")
        return ct.string_at(result.data, result.size)
    finally:
        ct.memset(source, 0, len(source))
        if result.data:
            ct.memset(result.data, 0, result.size)
            release(result.data)


def protect(password, idx, key):
    if not isinstance(password, str) or not password or any(c in password for c in "\x00\r\n"):
        raise ValueError("Hãy nhập mật khẩu trên một dòng.")
    return _dpapi(password.encode("utf-8"), f"MailDesk:{idx}:{key}".encode(), decrypt=False)


def unprotect(blob, idx, key):
    try:
        return _dpapi(blob, f"MailDesk:{idx}:{key}".encode(), decrypt=True).decode("utf-8")
    except UnicodeError:
        raise ValueError("Không đọc được mật khẩu đã lưu.") from None
