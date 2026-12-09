import logging
from pathlib import Path

import fitz
from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph
from pptx import Presentation

from .ocr_service import extract_text_from_pdf_page

logger = logging.getLogger(__name__)

SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".pptx", ".txt"}

PDF_OCR_MIN_TEXT_LENGTH = 40


def parse_document(file_path, language="unknown"):
    """
    Extract structured text from PDF, DOCX, PPTX, and TXT files.

    Preserves page numbers, headings, tables, and document metadata
    where available. PDF pages with insufficient digital text are
    processed with OCR.
    """
    path = Path(file_path)

    if not path.exists() or not path.is_file():
        raise FileNotFoundError("Document file not found")

    extension = path.suffix.lower()

    if extension not in SUPPORTED_EXTENSIONS:
        raise ValueError("Unsupported document format")

    if path.stat().st_size == 0:
        raise ValueError("Document file is empty")

    metadata = {}

    if extension == ".pdf":
        pages, metadata = _parse_pdf(path, language=language)
    elif extension == ".docx":
        pages, metadata = _parse_docx(path)
    elif extension == ".pptx":
        pages = _parse_pptx(path)
    else:
        pages = _parse_txt(path)

    result = {
        "filename": path.name,
        "file_type": extension.lstrip("."),
        "total_pages": len(pages),
        "pages": pages,
    }

    if metadata:
        result["metadata"] = metadata

    return result


def _parse_pdf(path, language="unknown"):
    pages = []
    metadata = {}

    try:
        with fitz.open(path) as pdf:
            if pdf.is_encrypted:
                raise ValueError("Encrypted PDF files are not supported")

            raw_meta = pdf.metadata or {}
            for key in ("title", "author", "subject", "keywords"):
                val = raw_meta.get(key)
                if isinstance(val, str) and val.strip():
                    metadata[key] = val.strip()

            # Map page numbers (1-based) to outline/TOC titles if present.
            toc_by_page = {}
            try:
                for entry in pdf.get_toc(simple=True):
                    if len(entry) >= 3:
                        _level, title, page_num = entry[0], entry[1], entry[2]
                        if isinstance(page_num, int) and page_num >= 1 and isinstance(title, str) and title.strip():
                            toc_by_page.setdefault(page_num, []).append(title.strip())
            except Exception:
                toc_by_page = {}

            for index, page in enumerate(pdf):
                page_number = index + 1
                content = page.get_text("text").strip()

                if len(content) < PDF_OCR_MIN_TEXT_LENGTH:
                    try:
                        ocr_content = extract_text_from_pdf_page(
                            page,
                            language=language,
                            psm=6,
                            dpi=300,
                        )

                        if (
                            ocr_content
                            and len(ocr_content.strip()) > len(content)
                        ):
                            content = ocr_content.strip()

                    except Exception:
                        logger.exception(
                            "OCR failed for PDF page %s in file '%s'. "
                            "Preserving available digital text.",
                            page_number,
                            path.name,
                        )

                page_entry = {
                    "page_number": page_number,
                    "content": content,
                }

                if page_number in toc_by_page:
                    page_entry["title"] = " / ".join(toc_by_page[page_number])

                pages.append(page_entry)

    except ValueError:
        raise
    except Exception as exc:
        raise RuntimeError(
            f"Unable to read PDF file '{path.name}'"
        ) from exc

    return pages, metadata


def _paragraph_has_page_break(element) -> bool:
    """Detect explicit or rendered page breaks inside a DOCX paragraph XML."""
    for child in element.iter():
        tag = child.tag
        if tag.endswith("}br") and child.attrib.get(
            "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}type"
        ) == "page":
            return True
        if tag.endswith("}lastRenderedPageBreak"):
            return True
    return False


def _format_docx_paragraph(paragraph: Paragraph) -> str:
    text = paragraph.text.strip()
    if not text:
        return ""

    style_name = (paragraph.style.name if paragraph.style else "") or ""
    if style_name.startswith("Heading "):
        try:
            level = int(style_name.split(" ", 1)[1].strip())
            level = max(1, min(level, 6))
            return f"{'#' * level} {text}"
        except (ValueError, IndexError):
            return f"## {text}"
    if style_name == "Title":
        return f"# {text}"

    return text


def _parse_docx(path):
    document = Document(path)
    metadata = {}

    core = document.core_properties
    for attr in ("title", "author", "subject", "keywords"):
        val = getattr(core, attr, None)
        if isinstance(val, str) and val.strip():
            metadata[attr] = val.strip()

    pages_parts = [[]]
    table_count = 0

    # Iterate over body elements to preserve paragraph/table order and page breaks.
    for element in document.element.body.iterchildren():
        if element.tag.endswith("}p"):
            paragraph = Paragraph(element, document)
            formatted = _format_docx_paragraph(paragraph)

            if formatted:
                pages_parts[-1].append(formatted)

            if _paragraph_has_page_break(element) and pages_parts[-1]:
                pages_parts.append([])

        elif element.tag.endswith("}tbl"):
            table = Table(element, document)
            table_count += 1

            pages_parts[-1].append(f"[Table {table_count}]")

            for row in table.rows:
                cells = [
                    cell.text.strip().replace("\n", " ")
                    for cell in row.cells
                ]

                pages_parts[-1].append(" | ".join(cells))

    # Include section headers and footers where available.
    extra_parts = []
    for section_index, section in enumerate(
        document.sections,
        start=1,
    ):
        header_text = "\n".join(
            paragraph.text.strip()
            for paragraph in section.header.paragraphs
            if paragraph.text.strip()
        )

        if header_text:
            extra_parts.append(
                f"[Section {section_index} Header]\n{header_text}"
            )

        footer_text = "\n".join(
            paragraph.text.strip()
            for paragraph in section.footer.paragraphs
            if paragraph.text.strip()
        )

        if footer_text:
            extra_parts.append(
                f"[Section {section_index} Footer]\n{footer_text}"
            )

    pages = []
    for idx, parts in enumerate(pages_parts, start=1):
        content = "\n\n".join(parts).strip()
        if content:
            pages.append({
                "page_number": idx,
                "content": content,
            })

    if not pages:
        pages.append({
            "page_number": 1,
            "content": "",
        })

    if extra_parts:
        extra_text = "\n\n".join(extra_parts)
        if pages[-1]["content"]:
            pages[-1]["content"] = f"{pages[-1]['content']}\n\n{extra_text}"
        else:
            pages[-1]["content"] = extra_text

    return pages, metadata


def _extract_shape_text(shape, content_parts):
    """Extract text recursively from PowerPoint shapes."""
    if shape.has_text_frame:
        text = shape.text.strip()

        if text:
            content_parts.append(text)

    if shape.has_table:
        for row in shape.table.rows:
            cells = [
                cell.text.strip().replace("\n", " ")
                for cell in row.cells
            ]

            content_parts.append(" | ".join(cells))

    # Grouped shapes can contain nested text and tables.
    if shape.shape_type == 6:
        for child_shape in shape.shapes:
            _extract_shape_text(child_shape, content_parts)


def _parse_pptx(path):
    presentation = Presentation(path)
    pages = []

    for index, slide in enumerate(presentation.slides, start=1):
        content_parts = []

        for shape in slide.shapes:
            _extract_shape_text(shape, content_parts)

        pages.append({
            "page_number": index,
            "content": "\n\n".join(content_parts).strip(),
        })

    return pages


def _parse_txt(path):
    try:
        content = path.read_text(
            encoding="utf-8-sig",
            errors="strict",
        )
    except UnicodeDecodeError:
        content = path.read_text(
            encoding="utf-8",
            errors="replace",
        )

    return [{
        "page_number": 1,
        "content": content.strip(),
    }]
