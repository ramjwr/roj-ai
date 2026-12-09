
import shutil
import subprocess
import tempfile
from pathlib import Path
from urllib.parse import quote

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE

from .odp_parser import parse_odp


SUPPORTED_PRESENTATION_EXTENSIONS = {
    ".ppt",
    ".pptx",
    ".odp",
}

CONVERSION_TIMEOUT_SECONDS = 180


def parse_presentation(file_path):
    """
    Extract text from PPT, PPTX, and ODP presentations.
    """
    path = Path(file_path)

    if not path.exists() or not path.is_file():
        raise FileNotFoundError("Presentation file not found")

    extension = path.suffix.lower()

    if extension not in SUPPORTED_PRESENTATION_EXTENSIONS:
        raise ValueError("Unsupported presentation format")

    if extension == ".odp":
        return parse_odp(path)

    if extension == ".ppt":
        with tempfile.TemporaryDirectory(prefix="rojai_ppt_") as temp_dir:
            converted_path = _convert_ppt_to_pptx(
                path,
                Path(temp_dir),
            )

            return _parse_pptx(
                converted_path,
                original_path=path,
            )

    return _parse_pptx(path)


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


def _convert_ppt_to_pptx(path, output_directory):
    """
    Convert legacy PPT to PPTX using LibreOffice.
    The caller owns and cleans up output_directory.
    """
    libreoffice = _find_libreoffice()

    if not libreoffice:
        raise RuntimeError(
            "Legacy PPT files require LibreOffice. "
            "Install LibreOffice to enable PPT conversion."
        )

    output_directory.mkdir(parents=True, exist_ok=True)

    profile_directory = output_directory / "lo_profile"
    profile_directory.mkdir()

    profile_url = (
        "file:///"
        + quote(str(profile_directory.resolve()).replace("\\", "/"))
    )

    try:
        result = subprocess.run(
            [
                libreoffice,
                "--headless",
                f"-env:UserInstallation={profile_url}",
                "--convert-to",
                "pptx",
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

    converted_path = output_directory / f"{path.stem}.pptx"

    if result.returncode != 0 or not converted_path.is_file():
        details = (
            result.stderr or result.stdout or ""
        ).strip()

        raise RuntimeError(
            "LibreOffice could not convert the PPT file. "
            f"Details: {details or 'No additional details available.'}"
        )

    return converted_path

def _extract_speaker_notes(slide):
    """Extract speaker notes from a PowerPoint slide."""
    if not slide.has_notes_slide:
        return ""

    notes_frame = slide.notes_slide.notes_text_frame

    if notes_frame is None:
        return ""

    return notes_frame.text.strip()
def _parse_pptx(path, original_path=None):
    """
    Extract text from PPTX slides, including grouped shapes and tables.
    """
    try:
        presentation = Presentation(str(path))
        pages = []

        for slide_index, slide in enumerate(
            presentation.slides,
            start=1,
        ):
         content_parts = _extract_shapes_text(slide.shapes)

         speaker_notes = _extract_speaker_notes(slide)

         if speaker_notes:
             content_parts.append("[Speaker Notes]\n" + speaker_notes)

         pages.append({"page_number": slide_index, "content": "\n\n".join(content_parts).strip(),
    })
        source_path = original_path or path

        return {
            "filename": source_path.name,
            "file_type": source_path.suffix.lower().lstrip("."),
            "total_pages": len(pages),
            "pages": pages,
        }

    except Exception as exc:
        raise RuntimeError(
            f"Unable to parse presentation '{path.name}': {exc}"
        ) from exc


def _extract_shapes_text(shapes):
    """
    Extract text from shapes while preserving their collection order.
    """
    content_parts = []

    for shape in shapes:
        if shape.shape_type == MSO_SHAPE_TYPE.GROUP:
            content_parts.extend(
                _extract_shapes_text(shape.shapes)
            )
            continue

        if shape.has_table:
            table_text = _extract_table_text(shape.table)

            if table_text:
                content_parts.append(table_text)

            continue

        if shape.has_text_frame:
            text = shape.text.strip()

            if text:
                content_parts.append(text)

    return content_parts


def _extract_table_text(table):
    """
    Extract table rows and cells in their original order.
    """
    rows_text = []

    for row in table.rows:
        cells = [
            cell.text.strip().replace("\n", " ")
            for cell in row.cells
        ]

        if any(cells):
            rows_text.append(" | ".join(cells))

    return "\n".join(rows_text)
