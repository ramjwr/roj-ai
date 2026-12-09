
from pathlib import Path
import xml.etree.ElementTree as ET
from .academic_parser import parse_academic_file
from .doc_parser import parse_doc
from .document_parser import parse_document
from .ebook_parser import parse_ebook
from .email_parser import parse_email_file
from .image_parser import parse_image
from .jats_parser import parse_jats_file
from .media_parser import transcribe_media
from .notebook_parser import parse_notebook
from .odt_parser import parse_odt
from .odp_parser import parse_odp
from .presentation_parser import parse_presentation
from .rtf_parser import parse_rtf
from .spreadsheet_parser import parse_spreadsheet
from .web_text_parser import parse_web_text
from .structured_data_parser import parse_structured_data
from .config_data_parser import parse_config_data
def _is_jats_xml(file_path):
    """Check whether an XML file follows the JATS article structure."""
    try:
        root = ET.parse(file_path).getroot()

        root_name = root.tag.split("}")[-1].split(":")[-1]

        if root_name not in {"article", "sub-article"}:
            return False

        element_names = {
            element.tag.split("}")[-1].split(":")[-1]
            for element in root.iter()
        }

        return (
            "article-meta" in element_names
            or "journal-meta" in element_names
        )

    except (ET.ParseError, OSError, ValueError):
        return False
def _parse_xml_file(file_path):
    """Route JATS XML to the academic parser and other XML to the structured parser."""
    if _is_jats_xml(file_path):
        return parse_jats_file(file_path)

    return parse_structured_data(file_path)
PARSER_MAP = {
    # Documents
    ".pdf": parse_document,
    ".docx": parse_document,
    ".txt": parse_document,
    ".doc": parse_doc,
    ".rtf": parse_rtf,
    ".odt": parse_odt,

    # Presentations
    ".pptx": parse_presentation,
    ".ppt": parse_presentation,
    ".odp": parse_odp,

    # Spreadsheets
    ".xlsx": parse_spreadsheet,
    ".xls": parse_spreadsheet,
    ".csv": parse_spreadsheet,
    ".ods": parse_spreadsheet,

    # E-books
    ".epub": parse_ebook,

    # Jupyter Notebooks
    ".ipynb": parse_notebook,

    # Academic files
    ".tex": parse_academic_file,
    ".bib": parse_academic_file,
    ".ris": parse_academic_file,
    ".nbib": parse_academic_file,

    # JATS academic XML
    ".jats": parse_jats_file,
    ".nxml": parse_jats_file,

    # Email files
    ".eml": parse_email_file,
    ".mbox": parse_email_file,

    # Images
    ".png": parse_image,
    ".jpg": parse_image,
    ".jpeg": parse_image,
    ".tif": parse_image,
    ".tiff": parse_image,
    ".bmp": parse_image,
    ".webp": parse_image,

    # Audio and video
    ".mp3": transcribe_media,
    ".wav": transcribe_media,
    ".m4a": transcribe_media,
    ".mp4": transcribe_media,
    ".mov": transcribe_media,
    ".avi": transcribe_media,

    # HTML and Markdown
    ".html": parse_web_text,
    ".htm": parse_web_text,
    ".md": parse_web_text,
    ".markdown": parse_web_text,

    # Structured data
    ".json": parse_structured_data,
    ".xml": _parse_xml_file,

    # Configuration data
    ".yaml": parse_config_data,
    ".yml": parse_config_data,
    ".toml": parse_config_data,
}


SUPPORTED_EXTENSIONS = set(PARSER_MAP)


def parse_file(file_path, language="unknown"):
    """
    Route a file to its dedicated parser based on its extension.
    """
    path = Path(file_path)

    if not path.exists() or not path.is_file():
        raise FileNotFoundError("File not found")

    extension = path.suffix.lower()
    parser = PARSER_MAP.get(extension)

    if parser is None:
        raise ValueError(
            f"Unsupported file format: {extension or 'unknown'}"
        )

    if parser in {parse_image, transcribe_media, parse_document}:
        return parser(path, language=language)

    return parser(path)
