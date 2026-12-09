
from pathlib import Path

from bs4 import BeautifulSoup
from charset_normalizer import from_path


SUPPORTED_WEB_TEXT_EXTENSIONS = {
    ".html",
    ".htm",
    ".md",
    ".markdown",
}

HTML_REMOVE_TAGS = {
    "script",
    "style",
    "noscript",
    "svg",
    "nav",
    "iframe",
    "object",
    "embed",
    "template",
}

HTML_BLOCK_TAGS = {
    "address",
    "article",
    "aside",
    "blockquote",
    "div",
    "dl",
    "dt",
    "dd",
    "fieldset",
    "figcaption",
    "figure",
    "footer",
    "form",
    "h1",
    "h2",
    "h3",
    "h4",
    "h5",
    "h6",
    "header",
    "hr",
    "li",
    "main",
    "ol",
    "p",
    "pre",
    "section",
    "table",
    "tr",
    "ul",
}


def parse_web_text(file_path):
    """
    Extract readable text from HTML and Markdown files.
    """
    path = Path(file_path)

    if not path.exists() or not path.is_file():
        raise FileNotFoundError("File not found")

    extension = path.suffix.lower()

    if extension not in SUPPORTED_WEB_TEXT_EXTENSIONS:
        raise ValueError("Unsupported web text format")

    if path.stat().st_size == 0:
        raise ValueError("File is empty")

    try:
        content = _read_text(path)

        if extension in {".html", ".htm"}:
            content = _parse_html(content)

        return {
            "filename": path.name,
            "file_type": extension.lstrip("."),
            "total_pages": 1,
            "pages": [
                {
                    "page_number": 1,
                    "content": content.strip(),
                }
            ],
        }

    except Exception as exc:
        raise RuntimeError(
            f"Unable to parse web text file '{path.name}': {exc}"
        ) from exc


def _read_text(path):
    """
    Read text using charset-normalizer with a safe UTF-8 fallback.
    """
    try:
        result = from_path(path).best()

        if result is not None:
            return str(result)

    except (OSError, ValueError):
        pass

    return path.read_text(
        encoding="utf-8-sig",
        errors="replace",
    )


def _parse_html(content):
    """
    Extract readable HTML text while preserving document structure.
    """
    soup = BeautifulSoup(content, "html.parser")

    for element in soup.find_all(HTML_REMOVE_TAGS):
        element.decompose()

    # Remove common non-content elements.
    for element in soup.find_all(
        ["meta", "link", "source", "track"]
    ):
        element.decompose()

    # Preserve structural boundaries between HTML blocks.
    for element in soup.find_all(HTML_BLOCK_TAGS):
        element.insert_before("\n")
        element.insert_after("\n")

    # Preserve table cell boundaries.
    for cell in soup.find_all(["td", "th"]):
        cell.insert_before(" | ")

    for element in soup.find_all("br"):
        element.replace_with("\n")

    text = soup.get_text(separator="", strip=False)

    lines = [
        line.strip()
        for line in text.splitlines()
        if line.strip()
    ]

    return "\n".join(lines)
