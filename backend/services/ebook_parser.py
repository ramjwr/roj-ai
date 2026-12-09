
from pathlib import Path
import re

from ebooklib import epub, ITEM_DOCUMENT
from bs4 import BeautifulSoup, Tag


SUPPORTED_EBOOK_EXTENSIONS = {
    ".epub",
}


BLOCK_ELEMENTS = {
    "p",
    "h1",
    "h2",
    "h3",
    "h4",
    "h5",
    "h6",
    "blockquote",
    "li",
    "pre",
}


def parse_ebook(file_path):
    """
    Extract structured chapters and metadata from an EPUB ebook.
    """
    path = Path(file_path)

    if not path.exists() or not path.is_file():
        raise FileNotFoundError("Ebook file not found")

    extension = path.suffix.lower()

    if extension not in SUPPORTED_EBOOK_EXTENSIONS:
        raise ValueError("Unsupported ebook format")

    try:
        book = epub.read_epub(str(path))
    except Exception as exc:
        raise ValueError(
            f"Unable to read EPUB file: {path.name}"
        ) from exc

    chapters = []
    ordered_items = _get_reading_order(book)

    for item in ordered_items:
        if item.get_type() != ITEM_DOCUMENT:
            continue

        chapter = _extract_chapter(item)

        if not chapter["content"]:
            continue

        chapter["chapter_number"] = len(chapters) + 1
        chapters.append(chapter)

    metadata = _extract_metadata(book)

    return {
        "filename": path.name,
        "file_type": "epub",
        "metadata": metadata,
        "total_chapters": len(chapters),
        "chapters": chapters,
    }


def _extract_metadata(book):
    """Extract basic Dublin Core metadata from an EPUB book."""

    def get_first_metadata(name):
        values = book.get_metadata("DC", name)

        if not values:
            return ""

        return str(values[0][0]).strip()

    return {
        "title": get_first_metadata("title"),
        "author": get_first_metadata("creator"),
        "language": get_first_metadata("language"),
        "publisher": get_first_metadata("publisher"),
        "description": get_first_metadata("description"),
        "identifier": get_first_metadata("identifier"),
    }


def _get_reading_order(book):
    """Return document items in the EPUB spine reading order."""
    ordered_items = []
    seen_ids = set()

    for entry in book.spine:
        if isinstance(entry, tuple):
            item_id = entry[0]
            linear = entry[1] if len(entry) > 1 else "yes"

            if str(linear).lower() == "no":
                continue
        else:
            item_id = entry

        item = book.get_item_with_id(item_id)

        if item is None:
            continue

        if item.get_type() != ITEM_DOCUMENT:
            continue

        item_id = item.get_id()

        if item_id in seen_ids:
            continue

        ordered_items.append(item)
        seen_ids.add(item_id)

    # Fallback only when the EPUB has no usable spine entries.
    if not ordered_items:
        for item in book.get_items_of_type(ITEM_DOCUMENT):
            ordered_items.append(item)

    return ordered_items


def _normalize_text(value):
    """Normalize whitespace while preserving paragraph boundaries."""
    if not value:
        return ""

    lines = []

    for line in value.splitlines():
        cleaned = re.sub(r"\s+", " ", line).strip()

        if cleaned:
            lines.append(cleaned)

    return "\n\n".join(lines)


def _get_element_text(element):
    """Extract readable text from an HTML element."""
    return _normalize_text(
        element.get_text(" ", strip=True)
    )


def _extract_headings(soup):
    """Extract unique chapter headings in document order."""
    headings = []
    seen = set()

    for heading in soup.find_all(
        ["h1", "h2", "h3", "h4", "h5", "h6"]
    ):
        text = _get_element_text(heading)

        if text and text not in seen:
            headings.append(text)
            seen.add(text)

    return headings


def _extract_content_blocks(body):
    """
    Extract readable content blocks without duplicating
    nested paragraphs and list items.
    """
    content_parts = []

    for element in body.find_all(BLOCK_ELEMENTS):
        # Avoid extracting a paragraph or list item separately
        # when it is nested inside another selected block.
        parent = element.parent
        nested_in_block = False

        while isinstance(parent, Tag) and parent is not body:
            if parent.name in BLOCK_ELEMENTS:
                nested_in_block = True
                break

            parent = parent.parent

        if nested_in_block:
            continue

        text = _get_element_text(element)

        if text:
            content_parts.append(text)

    return content_parts


def _extract_chapter(item):
    """Extract title, headings, and readable text from an EPUB item."""
    try:
        html_content = item.get_content()
        soup = BeautifulSoup(
            html_content,
            "html.parser"
        )
    except Exception as exc:
        raise ValueError(
            f"Unable to parse EPUB document: {item.get_name()}"
        ) from exc

    # Remove non-readable elements.
    for element in soup([
        "script",
        "style",
        "noscript",
        "svg",
        "template",
    ]):
        element.decompose()

    title_element = soup.find("title")

    title = (
        _get_element_text(title_element)
        if title_element
        else ""
    )

    headings = _extract_headings(soup)

    if not title and headings:
        title = headings[0]

    if not title:
        title = Path(item.get_name()).stem

    body = soup.body or soup

    # Remove navigation and repeated page decorations.
    for element in body.find_all([
        "nav",
        "header",
        "footer",
    ]):
        element.decompose()

    content_parts = _extract_content_blocks(body)

    # Fallback for non-standard EPUB XHTML structures.
    if not content_parts:
        fallback_text = _normalize_text(
            body.get_text("\n", strip=True)
        )

        if fallback_text:
            content_parts.append(fallback_text)

    content = "\n\n".join(content_parts)

    return {
        "title": title,
        "content": content,
        "headings": headings,
    }
