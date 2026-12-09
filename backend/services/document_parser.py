import logging
from pathlib import Path

logger = logging.getLogger(__name__)
from pathlib import Path

import fitz
from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph
from pptx import Presentation

from .ocr_service import extract_text_from_pdf_page


SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".pptx", ".txt"}

PDF_OCR_MIN_TEXT_LENGTH = 40


def parse_document(file_path, language="unknown"):
    """
    Extract structured text from PDF, DOCX, PPTX, and TXT files.

    PDF pages with insufficient digital text are processed with OCR.
    Each page is handled independently so one OCR failure does not
    prevent extraction from the remaining pages.
    """
    path = Path(file_path)

    if not path.exists() or not path.is_file():
        raise FileNotFoundError("Document file not found")

    extension = path.suffix.lower()

    if extension not in SUPPORTED_EXTENSIONS:
        raise ValueError("Unsupported document format")

    if path.stat().st_size == 0:
        raise ValueError("Document file is empty")

    if extension == ".pdf":
        pages = _parse_pdf(path, language=language)
    elif extension == ".docx":
        pages = _parse_docx(path)
    elif extension == ".pptx":
        pages = _parse_pptx(path)
    else:
        pages = _parse_txt(path)

    return {
        "filename": path.name,
        "file_type": extension.lstrip("."),
        "total_pages": len(pages),
        "pages": pages,
    }


def _parse_pdf(path, language="unknown"):
    pages = []

    try:
        with fitz.open(path) as pdf:
            if pdf.is_encrypted:
                raise ValueError("Encrypted PDF files are not supported")

            for index, page in enumerate(pdf):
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
                      index + 1,
                     path.name,
                    )

                pages.append({
                    "page_number": index + 1,
                    "content": content,
                })

    except ValueError:
        raise
    except Exception as exc:
        raise RuntimeError(
            f"Unable to read PDF file '{path.name}'"
        ) from exc

    return pages


def _parse_docx(path):
    document = Document(path)
    content_parts = []

    # Iterate over body elements to preserve paragraph/table order.
    for element in document.element.body.iterchildren():
        if element.tag.endswith("}p"):
            paragraph = Paragraph(element, document)
            text = paragraph.text.strip()

            if text:
                content_parts.append(text)

        elif element.tag.endswith("}tbl"):
            table = Table(element, document)
            table_index = len([
                part for part in content_parts
                if part.startswith("[Table ") and part.endswith("]")
            ]) + 1

            content_parts.append(f"[Table {table_index}]")

            for row in table.rows:
                cells = [
                    cell.text.strip().replace("\n", " ")
                    for cell in row.cells
                ]

                content_parts.append(" | ".join(cells))

    # Include section headers and footers where available.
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
            content_parts.append(
                f"[Section {section_index} Header]\n{header_text}"
            )

        footer_text = "\n".join(
            paragraph.text.strip()
            for paragraph in section.footer.paragraphs
            if paragraph.text.strip()
        )

        if footer_text:
            content_parts.append(
                f"[Section {section_index} Footer]\n{footer_text}"
            )

    content = "\n\n".join(content_parts).strip()

    return [{
        "page_number": 1,
        "content": content,
    }]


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
