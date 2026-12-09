from docx.document import Document as _Document
import shutil
import subprocess
import tempfile
from pathlib import Path
from urllib.parse import quote

from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph
from docx.oxml.text.paragraph import CT_P
from docx.oxml.table import CT_Tbl
from docx.table import _Cell


SUPPORTED_DOC_EXTENSIONS = {".doc"}
CONVERSION_TIMEOUT_SECONDS = 180


def parse_doc(file_path):
    """
    Convert a legacy DOC file to DOCX using LibreOffice,
    then extract paragraphs, tables, headers, and footers.
    """
    path = Path(file_path)

    if not path.exists() or not path.is_file():
        raise FileNotFoundError("DOC file not found")

    if path.suffix.lower() not in SUPPORTED_DOC_EXTENSIONS:
        raise ValueError("Unsupported document format")

    with tempfile.TemporaryDirectory(prefix="rojai_doc_") as temp_dir:
        converted_path = _convert_doc_to_docx(
            path,
            Path(temp_dir),
        )

        try:
            document = Document(str(converted_path))
            content_parts = []

            # Preserve paragraph and table order in the document body.
            content_parts.extend(
                _extract_block_items(document)
            )

            # Extract section headers and footers.
            for section_index, section in enumerate(
                document.sections,
                start=1,
            ):
                header_text = _extract_block_items(section.header)

                if header_text:
                    content_parts.append(
                        f"[Header {section_index}]\n"
                        + "\n\n".join(header_text)
                    )

                footer_text = _extract_block_items(section.footer)

                if footer_text:
                    content_parts.append(
                        f"[Footer {section_index}]\n"
                        + "\n\n".join(footer_text)
                    )

            content = "\n\n".join(content_parts).strip()

            return {
                "filename": path.name,
                "file_type": "doc",
                "total_pages": 1,
                "pages": [
                    {
                        "page_number": 1,
                        "content": content,
                    }
                ],
            }

        except Exception as exc:
            raise RuntimeError(
                f"Unable to parse DOC file '{path.name}': {exc}"
            ) from exc


def _find_libreoffice():
    """
    Locate LibreOffice executable.
    """
    executable = (
        shutil.which("soffice")
        or shutil.which("libreoffice")
    )

    if executable:
        return executable

    common_paths = [
        Path(r"C:\Program Files\LibreOffice\program\soffice.exe"),
        Path(r"C:\Program Files (x86)\LibreOffice\program\soffice.exe"),
    ]

    for candidate in common_paths:
        if candidate.is_file():
            return str(candidate)

    return None


def _convert_doc_to_docx(path, output_directory):
    """
    Convert DOC to DOCX in a caller-managed temporary directory.
    """
    libreoffice = _find_libreoffice()

    if not libreoffice:
        raise RuntimeError(
            "Legacy DOC files require LibreOffice. "
            "Install LibreOffice to enable DOC conversion."
        )

    output_directory.mkdir(parents=True, exist_ok=True)

    profile_directory = output_directory / "lo_profile"
    profile_directory.mkdir()

    profile_url = (
        "file:///"
        + quote(
            str(profile_directory.resolve()).replace("\\", "/")
        )
    )

    try:
        result = subprocess.run(
            [
                libreoffice,
                "--headless",
                f"-env:UserInstallation={profile_url}",
                "--convert-to",
                "docx",
                "--outdir",
                str(output_directory),
                str(path.resolve()),
            ],
            capture_output=True,
            text=True,
            timeout=CONVERSION_TIMEOUT_SECONDS,
            check=False,
        )

    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(
            f"LibreOffice conversion timed out for '{path.name}'."
        ) from exc

    except OSError as exc:
        raise RuntimeError(
            f"Unable to start LibreOffice: {exc}"
        ) from exc

    converted_path = output_directory / f"{path.stem}.docx"

    if result.returncode != 0 or not converted_path.is_file():
        details = (
            result.stderr or result.stdout or ""
        ).strip()

        raise RuntimeError(
            "LibreOffice could not convert the DOC file. "
            f"Details: {details or 'No additional details available.'}"
        )

    return converted_path


def _extract_block_items(parent):
    """
    Extract paragraphs and tables in their original XML order.
    """
    content_parts = []

    if isinstance(parent, _Document):
        element = parent.element.body
    elif isinstance(parent, _Cell):
        element = parent._tc
    else:
        element = parent._element

    for child in element.iterchildren():
        if isinstance(child, CT_P):
            text = Paragraph(child, parent).text.strip()

            if text:
                content_parts.append(text)

        elif isinstance(child, CT_Tbl):
            table_text = _extract_table(
                Table(child, parent)
            )

            if table_text:
                content_parts.append(table_text)

    return content_parts

def _extract_table(table):
    """
    Extract table rows, cells, and nested tables.
    """
    rows_text = []

    for row in table.rows:
        cells_text = []

        for cell in row.cells:
            cell_parts = _extract_block_items(cell)
            cells_text.append("\n".join(cell_parts))

        if any(value.strip() for value in cells_text):
            rows_text.append(" | ".join(cells_text))

    return "\n".join(rows_text)
