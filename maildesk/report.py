"""Tạo sổ Excel tĩnh, lưu nguyên tử trong thư mục do người dùng chọn."""
from datetime import datetime, timezone
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from .domain import DONE
from .importer import HEADERS


def _save(book, destination):
    path = Path(destination)
    tmp = None
    try:
        if path.suffix.lower() != ".xlsx":
            raise ValueError("Chọn tệp có đuôi .xlsx.")
        with NamedTemporaryFile(dir=path.parent, prefix=".maildesk-", suffix=".xlsx", delete=False) as handle:
            tmp = Path(handle.name)
            book.save(handle)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp, path)
    finally:
        book.close()
        if tmp is not None:
            tmp.unlink(missing_ok=True)


_HEADER = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
_BODY = Font(name="Calibri", size=11, color="19304A")
_COLORS = [PatternFill("solid", fgColor=c) for c in ("193658", "EAF6F3", "FFFFFF")]
_ALIGN = Alignment(vertical="center", indent=1, horizontal="left")


def _row(sheet, values, index=1, *, header=False):
    if header:
        sheet.row_dimensions[index].height = 29
    for col in range(1, len(values) + 1):
        cell = sheet.cell(index, col, values[col - 1])
        if isinstance(cell.value, str):
            cell.data_type = "s"
        if isinstance(cell.value, datetime):
            cell.number_format = "dd/mm/yyyy hh:mm:ss"
        cell.font = _HEADER if header else _BODY
        cell.fill = _COLORS[0 if header else 1 + index % 2]
        cell.alignment = _ALIGN


def _format(sheet, headers, widths):
    sheet.sheet_view.showGridLines = False
    sheet.freeze_panes = "A2"
    sheet.sheet_format.defaultRowHeight = 22
    sheet.sheet_properties.tabColor = "087C70"
    for idx, width in enumerate(widths, 1):
        sheet.column_dimensions[get_column_letter(idx)].width = width
    _row(sheet, headers, header=True)


def save_template(destination):
    book = Workbook()
    book.active.title = "Dự kiến"
    _format(book.active, HEADERS, (42, 50))
    _save(book, destination)


def export_confirmed(store, destination, query="", state=None, archived=False):
    if archived or state not in (None, DONE):
        raise ValueError("Không có địa chỉ đã xác nhận trong phạm vi này.")
    records = store.rows(query=query, state=DONE, archived=False)
    if not records:
        raise ValueError("Chưa có địa chỉ đã xác nhận để xuất.")
    book = Workbook()
    sheet = book.active
    sheet.title = "Đã xác nhận"
    _format(sheet, ("STT", "Địa chỉ Gmail", "Thời điểm xác nhận (UTC)", "Trạng thái"),
            (12, 50, 34, 24))
    for n, item in enumerate(records, 1):
        date = datetime.fromisoformat(item["confirmed_at"]).astimezone(timezone.utc).replace(tzinfo=None)
        _row(sheet, (n, item["actual"], date, DONE), n + 1)
    sheet.auto_filter.ref = f"A1:D{len(records) + 1}"
    summary = book.create_sheet("Tổng hợp")
    _format(summary, ("Trạng thái trong báo cáo", "Số địa chỉ"), (34, 18))
    _row(summary, (DONE, len(records)), 2)
    _save(book, destination)
    return len(records)
