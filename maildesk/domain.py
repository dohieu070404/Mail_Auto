"""Quy tắc cục bộ cho địa chỉ Gmail cá nhân."""
from datetime import datetime, timezone
import re
import secrets
import unicodedata

DRAFT = "Dự kiến"
PENDING = "Chờ xác minh"
DONE = "Đã xác nhận"
FAILED = "Chưa thành công"
STATES = (DRAFT, PENDING, DONE, FAILED)


class Duplicate(ValueError):
    """Đã dùng khóa so trùng ở một dòng khác."""


def gmail_address(raw):
    if not isinstance(raw, str) or not raw.strip():
        raise ValueError("Tên Gmail không được để trống.")
    text = raw.strip()
    if not text.isascii():
        raise ValueError("Tên Gmail chỉ dùng chữ cái không dấu, số và dấu chấm.")
    user, sep, domain = text.lower().partition("@")
    if sep and domain != "gmail.com":
        raise ValueError("Tên miền phải là @gmail.com.")
    if "+" in user:
        raise ValueError("Tên Gmail cá nhân không dùng dấu cộng.")
    if user.startswith(".") or user.endswith(".") or ".." in user:
        raise ValueError("Dấu chấm không được ở đầu, cuối hay liền nhau.")
    if not re.fullmatch("[a-z0-9.]+", user):
        raise ValueError("Tên Gmail chỉ dùng chữ a–z, số và dấu chấm.")
    key = user.replace(".", "")
    if len(key) < 6 or len(user) > 30:
        raise ValueError("Tên Gmail cần ít nhất 6 chữ hoặc số, tối đa 30 ký tự kể cả dấu chấm.")
    return user + "@gmail.com", key


def clean_name(raw):
    if not isinstance(raw, str):
        raise ValueError("Họ tên phải là văn bản.")
    name = unicodedata.normalize("NFC", raw.strip())
    if name and (len(name) > 100 or not name[0].isalpha() or
                 any(not (c.isalpha() or c in " '-’") for c in name)):
        raise ValueError("Họ tên bắt đầu bằng chữ, tối đa 100 ký tự, không kèm số hay ký hiệu lạ.")
    return " ".join(name.split())


def fold(text):
    base = unicodedata.normalize("NFD", text.casefold().replace("đ", "d"))
    return "".join(c for c in base if not unicodedata.combining(c))


def suggest(name):
    return re.sub(r"[^a-z0-9]", "", fold(clean_name(name)))[:30]


def new_username(name, used):
    """Tên gợi ý khác các địa chỉ đã lưu, kể cả trong kho lưu trữ."""
    base = suggest(name)[:23] or ("mail" + secrets.token_hex(3))
    for _ in range(20):
        candidate = base + f"{secrets.randbelow(10_000_000):07d}"
        if candidate not in used:
            return candidate
    raise ValueError("Chưa tìm được tên khác trong sổ. Hãy nhập tên Gmail.")


def utcnow():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def local_time(stamp, short=False):
    if not stamp:
        return "—"
    local = datetime.fromisoformat(stamp).astimezone()
    return local.strftime("%d/%m/%Y  %H:%M" if short else "%d/%m/%Y  %H:%M:%S %Z")
