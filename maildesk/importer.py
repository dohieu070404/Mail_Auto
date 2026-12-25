"""Đọc một ảnh chụp của tệp Excel. Không giữ liên kết tới tệp sau khi xem trước."""
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
import re
from zipfile import BadZipFile, ZipFile, ZIP_DEFLATED, ZIP_STORED

from defusedxml import ElementTree as ET
from defusedxml.common import DefusedXmlException
from openpyxl import load_workbook

from .domain import clean_name, gmail_address, suggest

HEADERS = ("HoTen", "EmailDuKien")
MAX_ROWS = 10_000
MAX_FILE = 5 * 1024 * 1024
MAX_CONTENT = 24 * 1024 * 1024
VALID, DUPLICATE, INVALID = "Hợp lệ", "Trùng", "Lỗi"
FORMAT_ERROR = "Cần đúng hai cột HoTen, EmailDuKien. Hãy loại bỏ các cột khác và dữ liệu nhạy cảm."


@dataclass(frozen=True, slots=True)
class PreviewRow:
    line: int
    name: str
    address: str
    status: str
    reason: str = ""


def _inspect(package):
    files = package.infolist()
    keys = {f.filename.casefold() for f in files}
    if len(files) > 150 or len(files) != len(keys) or sum(f.file_size for f in files) > MAX_CONTENT:
        raise ValueError("Tệp có quá nhiều thành phần, trùng tên hoặc vượt 24 MiB khi giải nén.")
    if not {"[content_types].xml", "xl/workbook.xml"} <= keys:
        raise ValueError("Tệp không có cấu trúc của sổ Excel .xlsx.")
    sheets = 0
    for info in files:
        path = info.filename.casefold()
        if info.is_dir():
            continue
        if (info.flag_bits & 1 or info.compress_type not in (ZIP_DEFLATED, ZIP_STORED)
                or not path.endswith((".xml", ".rels"))
                or any(s in path for s in ("macrosheet", "vbaproject", "activex", "externallink",
                                           "embeddings", "connections", "querytables", "../"))):
            raise ValueError("Không hỗ trợ macro, đối tượng nhúng, liên kết ngoài hay tệp được bảo vệ.")
        if path.startswith("xl/worksheets/") and path.endswith(".xml"):
            sheets += 1
        if path not in ("[content_types].xml", "xl/workbook.xml") and not path.endswith(".rels") and not path.startswith("xl/"):
            continue
        # Kiểm tra các ô thật, kể cả khi thuộc tính dimension bị sửa hoặc đặt sai.
        with package.open(info) as stream:
            last_row = count = 0
            with_limit = path.startswith("xl/worksheets/") and path.endswith(".xml")
            for _, element in ET.iterparse(stream, events=("start",), forbid_dtd=True):
                count += 1
                if count > 200_000:
                    raise ValueError("Tệp có cấu trúc quá phức tạp.")
                tag = element.tag.rsplit("}", 1)[-1]
                attrs = element.attrib
                if tag in {"f", "formula", "formula1", "formula2", "definedName", "calculatedColumnFormula"}:
                    raise ValueError("Tệp có công thức hoặc tên đã định nghĩa. Hãy dán dưới dạng giá trị.")
                if tag == "Relationship" and attrs.get("TargetMode", "").casefold() == "external":
                    raise ValueError("Tệp có liên kết ngoài. Hãy gỡ liên kết trước khi nhập.")
                if tag in ("Default", "Override", "Relationship"):
                    desc = (attrs.get("ContentType", "") + attrs.get("Type", "")).casefold()
                    if any(s in desc for s in ("macroenabled", "vbaproject", "macrosheet", "activex")):
                        raise ValueError("Không chấp nhận tệp chứa macro.")
                if tag == "row" and with_limit:
                    line = int(attrs.get("r", last_row + 1))
                    if line <= last_row or line > MAX_ROWS + 1:
                        raise ValueError("Số dòng không hợp lệ hoặc vượt giới hạn 10.000 dòng dữ liệu.")
                    last_row = line
                if tag == "c":
                    if attrs.get("t") in ("e", "str"):
                        raise ValueError("Tệp chứa ô lỗi hoặc kết quả công thức. Hãy sửa ô trước khi nhập.")
                    ref = re.fullmatch(r"([AB])([1-9][0-9]{0,4})", attrs.get("r", ""))
                    if not ref or int(ref[2]) != last_row:
                        raise ValueError(FORMAT_ERROR)
                element.clear()
    if sheets != 1:
        raise ValueError("Chỉ nhập sổ có đúng một trang tính theo mẫu.")


def _read(data):
    try:
        with ZipFile(BytesIO(data)) as package:
            _inspect(package)
        book = load_workbook(BytesIO(data), read_only=True, keep_links=False, data_only=False)
        try:
            if len(book.sheetnames) != 1 or len(book.worksheets) != 1 or book.active.sheet_state != "visible":
                raise ValueError("Cần đúng một trang tính hiển thị.")
            sheet = book.worksheets[0]
            sheet.reset_dimensions()
            rows = sheet.iter_rows(max_col=2, values_only=True)
            if next(rows, None) != HEADERS:
                raise ValueError(FORMAT_ERROR)
            return list(rows)
        finally:
            book.close()
    except (DefusedXmlException, ET.ParseError, BadZipFile) as exc:
        raise ValueError("Tệp Excel hỏng hoặc có nội dung XML không an toàn.") from exc
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError("Không đọc được cấu trúc tệp. Hãy dùng mẫu .xlsx của MailDesk.") from exc


def preview(path, known):
    path = Path(path)
    if path.suffix.casefold() != ".xlsx":
        raise ValueError("Chỉ chấp nhận tệp .xlsx, không nhận .xls hay .xlsm.")
    with path.open("rb") as f:
        data = f.read(MAX_FILE + 1)
    if len(data) > MAX_FILE:
        raise ValueError("Tệp lớn hơn 5 MiB. Hãy chia thành nhiều tệp.")
    result, seen = [], {}
    for line, (name, raw) in enumerate(_read(data), 2):
        if name is None and raw is None:
            continue
        try:
            name = clean_name("" if name is None else name)
            if raw is None or (isinstance(raw, str) and not raw.strip()):
                raw = suggest(name)
            address, key = gmail_address(raw)
        except ValueError as exc:
            result.append(PreviewRow(line, "", "", INVALID, str(exc)))
            continue
        if key in known:
            result.append(PreviewRow(line, name, address, DUPLICATE, "Đã có trong sổ hoặc kho lưu trữ"))
        elif key in seen:
            result.append(PreviewRow(line, name, address, DUPLICATE, f"Trùng dòng {seen[key]} trong tệp"))
        else:
            seen[key] = line
            result.append(PreviewRow(line, name, address, VALID))
    if not result:
        raise ValueError("Tệp chưa có dữ liệu bên dưới hàng tiêu đề.")
    return result


def commit_preview(store, rows):
    return store.import_rows((r.name, r.address) for r in rows if r.status == VALID)
