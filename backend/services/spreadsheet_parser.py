
import csv
from datetime import datetime, date, time
from pathlib import Path

import openpyxl
import xlrd
from charset_normalizer import from_bytes
from odf.opendocument import load
from odf.table import (
    Table,
    TableRow,
    TableCell,
    CoveredTableCell,
)
from odf.text import P


SUPPORTED_SPREADSHEET_EXTENSIONS = {
    ".xlsx",
    ".xls",
    ".csv",
    ".ods",
}

MAX_ODS_REPEATED_CELLS = 10000
MAX_ODS_REPEATED_ROWS = 10000
def parse_spreadsheet(file_path):
    """Extract structured data from spreadsheet files."""
    path = Path(file_path)

    if not path.exists() or not path.is_file():
        raise FileNotFoundError("Spreadsheet file not found")

    extension = path.suffix.lower()

    if extension not in SUPPORTED_SPREADSHEET_EXTENSIONS:
        raise ValueError("Unsupported spreadsheet format")

    parsers = {
        ".xlsx": _parse_xlsx,
        ".xls": _parse_xls,
        ".csv": _parse_csv,
        ".ods": _parse_ods,
    }

    sheets = parsers[extension](path)

    return {
        "filename": path.name,
        "file_type": extension.lstrip("."),
        "total_sheets": len(sheets),
        "sheets": sheets,
    }


def _clean_cell_value(value):
    """Convert cell values into readable text."""
    if value is None:
        return ""

    if isinstance(value, bool):
        return str(value)

    if isinstance(value, (datetime, date, time)):
        return value.isoformat()

    if isinstance(value, float) and value.is_integer():
        return str(int(value))

    return str(value).strip()


def _build_sheet(sheet_name, raw_rows):
    """Build a consistent representation of spreadsheet rows."""
    rows = []

    for row_number, raw_row in enumerate(raw_rows, start=1):
        cells = [_clean_cell_value(value) for value in raw_row]

        if not any(cells):
            continue

        rows.append({
            "row_number": row_number,
            "cells": cells,
            "content": " | ".join(cells),
        })

    return {
        "sheet_name": sheet_name,
        "rows": rows,
        "content": "\n".join(
            row["content"] for row in rows
        ),
    }


def _parse_xlsx(path):
    """Read XLSX workbooks using openpyxl."""
    workbook = openpyxl.load_workbook(
        path,
        read_only=True,
        data_only=True,
    )

    sheets = []

    try:
        for worksheet in workbook.worksheets:
            sheets.append(
                _build_sheet(
                    worksheet.title,
                    worksheet.iter_rows(values_only=True),
                )
            )
    finally:
        workbook.close()

    return sheets


def _parse_xls(path):
    """Read legacy XLS workbooks using xlrd."""
    workbook = xlrd.open_workbook(
        filename=str(path),
        on_demand=True,
    )

    sheets = []

    try:
        for worksheet in workbook.sheets():
            raw_rows = []

            for row_index in range(worksheet.nrows):
                row_values = []

                for column_index in range(worksheet.ncols):
                    cell = worksheet.cell(
                        row_index,
                        column_index,
                    )

                    value = cell.value

                    if cell.ctype == xlrd.XL_CELL_DATE:
                        try:
                            value = xlrd.xldate.xldate_as_datetime(
                                value,
                                workbook.datemode,
                            )
                        except (ValueError, OverflowError):
                            pass

                    elif cell.ctype == xlrd.XL_CELL_BOOLEAN:
                        value = bool(value)

                    elif cell.ctype in (
                        xlrd.XL_CELL_EMPTY,
                        xlrd.XL_CELL_BLANK,
                        xlrd.XL_CELL_ERROR,
                    ):
                        value = ""

                    row_values.append(value)

                raw_rows.append(row_values)

            sheets.append(
                _build_sheet(
                    worksheet.name,
                    raw_rows,
                )
            )
    finally:
        workbook.release_resources()

    return sheets


def _detect_csv_encoding(path):
    """Detect CSV text encoding."""
    with path.open("rb") as file:
        raw_data = file.read(65536)

    if not raw_data:
        return "utf-8-sig"

    detected = from_bytes(raw_data).best()

    if detected is None:
        return "utf-8-sig"

    return detected.encoding or "utf-8-sig"


def _detect_csv_dialect(sample):
    """Detect CSV delimiter and quoting rules."""
    try:
        return csv.Sniffer().sniff(
            sample,
            delimiters=",;\t|",
        )
    except csv.Error:
        return csv.excel


def _parse_csv(path):
    """Read CSV files with automatic encoding and delimiter detection."""
    encoding = _detect_csv_encoding(path)

    with path.open(
        "r",
        encoding=encoding,
        newline="",
    ) as file:
        sample = file.read(8192)
        file.seek(0)

        dialect = _detect_csv_dialect(sample)

        raw_rows = list(csv.reader(file, dialect))

    return [
        _build_sheet(path.stem, raw_rows)
    ]


def _extract_node_text(node):
    """Recursively extract text from an ODF node."""
    parts = []

    for child in getattr(node, "childNodes", []):
        if getattr(child, "nodeType", None) == 3:
            parts.append(child.data)

        elif getattr(child, "nodeType", None) == 1:
            parts.append(_extract_node_text(child))

    return "".join(parts)


def _get_ods_cell_text(cell):
    """Extract text and typed values from an ODS cell."""
    value_type = cell.getAttribute("valuetype")

    if value_type == "float":
        value = cell.getAttribute("value")
        if value is not None:
            return value

    elif value_type == "percentage":
        value = cell.getAttribute("value")
        if value is not None:
            return f"{value}%"

    elif value_type == "currency":
        value = cell.getAttribute("value")
        currency = cell.getAttribute("currency")
        if value is not None:
            return f"{value} {currency or ''}".strip()

    elif value_type == "date":
        value = cell.getAttribute("datevalue")
        if value is not None:
            return value

    elif value_type == "time":
        value = cell.getAttribute("timevalue")
        if value is not None:
            return value

    elif value_type == "boolean":
        value = cell.getAttribute("booleanvalue")
        if value is not None:
            return value

    paragraphs = cell.getElementsByType(P)
    parts = []

    for paragraph in paragraphs:
        paragraph_text = _extract_node_text(
            paragraph
        ).strip()

        if paragraph_text:
            parts.append(paragraph_text)

    return " ".join(parts)


def _get_repeat_count(cell, attribute):
    """Read an ODS repetition attribute safely."""
    value = cell.getAttribute(attribute)

    if value is None:
        return 1

    try:
        count = int(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(
            f"Invalid ODS repetition value: {attribute}"
        ) from exc

    if count < 1:
        raise ValueError(
            f"ODS repetition value must be positive: {attribute}"
        )

    if count > MAX_ODS_REPEATED_CELLS:
        raise ValueError(
            f"ODS repetition exceeds the supported limit: {attribute}"
        )

    return count


def _parse_ods(path):
    """Read ODS spreadsheets using odfpy."""
    document = load(str(path))
    sheets = []

    for table in document.spreadsheet.getElementsByType(Table):
        raw_rows = []
        row_elements = table.getElementsByType(TableRow)

        for table_row in row_elements:
            row_values = []

            for cell in table_row.childNodes:
                cell_type = getattr(cell, "qname", None)

                if cell_type not in (
                    TableCell().qname,
                    CoveredTableCell().qname,
                ):
                    continue

                repeat = _get_repeat_count(
                    cell,
                    "numbercolumnsrepeated",
                )

                value = (
                    ""
                    if cell_type == CoveredTableCell().qname
                    else _get_ods_cell_text(cell)
                )

                row_values.extend([value] * repeat)

            row_repeat = _get_repeat_count(table_row,"numberrowsrepeated",)

            if row_repeat > MAX_ODS_REPEATED_ROWS:
             raise ValueError("ODS repeated rows exceed the supported limit")

            raw_rows.extend([row_values.copy() for _ in range(row_repeat)])

        sheets.append(
            _build_sheet(
                table.getAttribute("name") or "Sheet",
                raw_rows,
            )
        )

    return sheets
