
from pathlib import Path

from odf.opendocument import load
from odf.table import Table, TableCell, TableRow, CoveredTableCell
from odf.text import H, P


SUPPORTED_ODT_EXTENSIONS = {".odt"}
MAX_REPEATED_CELLS = 10000


def parse_odt(file_path):
    """
    Extract headings, paragraphs, and tables from an ODT document
    while preserving their document order.
    """
    path = Path(file_path)

    if not path.exists() or not path.is_file():
        raise FileNotFoundError("ODT file not found")

    if path.suffix.lower() not in SUPPORTED_ODT_EXTENSIONS:
        raise ValueError("Unsupported document format")

    try:
        document = load(str(path))
        content_parts = []

        for element in document.text.childNodes:
            if element.nodeType != element.ELEMENT_NODE:
                continue

            if element.qname[1] in {"h", "p"}:
                text = _extract_element_text(element)
                if text:
                    content_parts.append(text)

            elif element.qname[1] == "table":
                table_text = _extract_table_text(element)
                if table_text:
                    content_parts.append(table_text)

        content = "\n\n".join(content_parts).strip()

    except Exception as exc:
        raise RuntimeError(
            f"Unable to parse ODT file '{path.name}': {exc}"
        ) from exc

    return {
        "filename": path.name,
        "file_type": "odt",
        "total_pages": 1,
        "pages": [
            {
                "page_number": 1,
                "content": content,
            }
        ],
    }


def _extract_element_text(element):
    """
    Extract text recursively while preserving spaces and line breaks.
    """
    parts = []

    for node in element.childNodes:
        if node.nodeType == node.TEXT_NODE:
            parts.append(node.data)

        elif node.nodeType == node.ELEMENT_NODE:
            local_name = node.qname[1]

            if local_name == "s":
                try:
                    count = int(node.getAttribute("c") or 1)
                except (TypeError, ValueError):
                    count = 1

                parts.append(" " * max(1, min(count, 10000)))

            elif local_name == "tab":
                parts.append("\t")

            elif local_name == "line-break":
                parts.append("\n")

            else:
                parts.append(_extract_element_text(node))

    return "".join(parts).strip()

def _get_direct_table_rows(table):
    """
    Collect rows belonging to this table only.
    Traverse row-group containers but skip nested tables.
    """
    rows = []

    def walk(element):
        for child in element.childNodes:
            if child.nodeType != child.ELEMENT_NODE:
                continue

            local_name = child.qname[1]

            if local_name == "table-row":
                rows.append(child)

            elif local_name in {
                "table-rows",
                "table-header-rows",
            }:
                walk(child)

            # Nested tables are handled by _extract_cell_text.

    walk(table)
    return rows
def _extract_table_text(table):
    """
    Extract table rows and cells in document order.
    Avoid processing rows belonging to nested tables twice.
    """
    rows_text = []

    for row in _get_direct_table_rows(table):
        cells_text = []

        for cell in row.childNodes:
            if cell.nodeType != cell.ELEMENT_NODE:
                continue

            local_name = cell.qname[1]

            if local_name not in {"table-cell", "covered-table-cell"}:
                continue

            if local_name == "covered-table-cell":
                cells_text.append("")
                continue

            cell_text = _extract_cell_text(cell)
            repeat_count = _get_repeat_count(cell)

            cells_text.extend([cell_text] * repeat_count)

        if any(value.strip() for value in cells_text):
            row_text = " | ".join(cells_text)
            row_repeat = _get_row_repeat_count(row)

            rows_text.extend([row_text] * row_repeat)

    return "\n".join(rows_text)

def _extract_cell_text(cell):
    """
    Extract paragraphs and headings from a table cell.
    """
    parts = []

    for element in cell.childNodes:
        if element.nodeType != element.ELEMENT_NODE:
            continue

        if element.qname[1] in {"p", "h"}:
            text = _extract_element_text(element)
            if text:
                parts.append(text)

        elif element.qname[1] == "table":
            nested_table = _extract_table_text(element)
            if nested_table:
                parts.append(nested_table)

    return "\n".join(parts)

def _get_row_repeat_count(row):
    """
    Read repeated-row count with a safe expansion limit.
    """
    value = row.getAttribute("numberrowsrepeated")

    if not value:
        return 1

    try:
        count = int(value)
    except (TypeError, ValueError):
        return 1

    return max(1, min(count, MAX_REPEATED_CELLS))
def _get_repeat_count(element):
    """
    Read a repeated-cell count while limiting expansion.
    """
    value = element.getAttribute("numbercolumnsrepeated")

    if not value:
        return 1

    try:
        count = int(value)
    except (TypeError, ValueError):
        return 1

    return max(1, min(count, MAX_REPEATED_CELLS))
