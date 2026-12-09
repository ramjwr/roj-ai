
import codecs
import re
from pathlib import Path

from striprtf.striprtf import rtf_to_text


SUPPORTED_RTF_EXTENSIONS = {".rtf"}
DEFAULT_RTF_ENCODING = "cp1252"


def _detect_rtf_encoding(raw_content):
    """
    Detect the character encoding declared in an RTF document.
    Falls back to the standard Windows Western encoding.
    """
    header = raw_content[:4096].decode("ascii", errors="ignore")

    match = re.search(r"\\ansicpg(\d+)", header, flags=re.IGNORECASE)

    if not match:
        return DEFAULT_RTF_ENCODING

    codepage = match.group(1)

    try:
        encoding = f"cp{codepage}"
        return codecs.lookup(encoding).name
    except LookupError:
        return DEFAULT_RTF_ENCODING


def parse_rtf(file_path):
    """
    Extract text from an RTF document.

    Returns:
        {
            "filename": str,
            "file_type": "rtf",
            "total_pages": 1,
            "pages": [{"page_number": 1, "content": str}]
        }
    """
    path = Path(file_path)

    if not path.exists() or not path.is_file():
        raise FileNotFoundError("RTF file not found")

    if path.suffix.lower() not in SUPPORTED_RTF_EXTENSIONS:
        raise ValueError("Unsupported document format")

    try:
        raw_content = path.read_bytes()

        if not raw_content:
            content = ""
        else:
            encoding = _detect_rtf_encoding(raw_content)

            rtf_content = raw_content.decode(
                encoding,
                errors="replace"
            )

            content = rtf_to_text(
                rtf_content,
                encoding=encoding,
                errors="replace"
            ).strip()

    except (OSError, UnicodeError, ValueError) as exc:
        raise RuntimeError(
            f"Unable to parse RTF file '{path.name}': {exc}"
        ) from exc
    except Exception as exc:
        raise RuntimeError(
            f"Unexpected error while parsing RTF file '{path.name}': {exc}"
        ) from exc

    return {
        "filename": path.name,
        "file_type": "rtf",
        "total_pages": 1,
        "pages": [
            {
                "page_number": 1,
                "content": content,
            }
        ],
    }
