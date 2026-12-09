
from pathlib import Path

from odf.opendocument import load
from odf.draw import Page

SUPPORTED_ODP_EXTENSIONS = {".odp"}
MAX_REPEATED_SPACES = 10000


def parse_odp(file_path):
    """
    Extract text from ODP presentation slides.

    Preserves slide order and text-element order.
    Returns one page entry per presentation slide.
    """
    path = Path(file_path)

    if not path.exists() or not path.is_file():
        raise FileNotFoundError("ODP file not found")

    if path.suffix.lower() not in SUPPORTED_ODP_EXTENSIONS:
        raise ValueError("Unsupported presentation format")

    try:
        document = load(str(path))
        slides = document.getElementsByType(Page)
        pages = []

        for index, slide in enumerate(slides, start=1):
            content_parts = _extract_slide_text(slide)

            pages.append({
                "page_number": index,
                "content": "\n\n".join(content_parts).strip(),
            })

    except Exception as exc:
        raise RuntimeError(
            f"Unable to parse ODP file '{path.name}': {exc}"
        ) from exc

    return {
        "filename": path.name,
        "file_type": "odp",
        "total_pages": len(pages),
        "pages": pages,
    }


def _extract_slide_text(slide):
    """
    Extract headings and paragraphs in their original XML order.
    """
    parts = []

    def visit(node):
        for child in node.childNodes:
            if child.nodeType != child.ELEMENT_NODE:
                continue

            local_name = child.qname[1]

            if local_name in {"h", "p"}:
                text = _extract_element_text(child)
                if text:
                    parts.append(text)
            else:
                visit(child)

    visit(slide)
    return parts


def _extract_element_text(element):
    """
    Extract nested text while preserving spaces, tabs, and line breaks.
    """
    parts = []

    for node in element.childNodes:
        if node.nodeType == node.TEXT_NODE:
            parts.append(node.data)

        elif node.nodeType == node.ELEMENT_NODE:
            element_name = node.qname[1]

            if element_name == "s":
                count = _get_space_count(node)
                parts.append(" " * count)

            elif element_name == "tab":
                parts.append("\t")

            elif element_name == "line-break":
                parts.append("\n")

            else:
                parts.append(_extract_element_text(node))

    return "".join(parts).strip()


def _get_space_count(element):
    """
    Safely read the repeated-space count.
    """
    try:
        count = int(element.getAttribute("c") or 1)
    except (TypeError, ValueError):
        return 1

    return max(1, min(count, MAX_REPEATED_SPACES))
