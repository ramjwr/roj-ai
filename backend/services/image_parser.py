
from pathlib import Path

from .ocr_service import extract_text_from_image_file


SUPPORTED_IMAGE_EXTENSIONS = {
    ".png",
    ".jpg",
    ".jpeg",
    ".tif",
    ".tiff",
    ".bmp",
    ".webp",
}


def parse_image(file_path, language="unknown", psm=6):
    """
    Extract text from an image using the OCR service.

    Returns:
        {
            "filename": str,
            "file_type": str,
            "total_pages": 1,
            "pages": [
                {
                    "page_number": 1,
                    "content": str
                }
            ]
        }
    """
    path = Path(file_path)

    if not path.exists() or not path.is_file():
        raise FileNotFoundError("Image file not found")

    extension = path.suffix.lower()

    if extension not in SUPPORTED_IMAGE_EXTENSIONS:
        raise ValueError("Unsupported image format")

    if path.stat().st_size == 0:
        raise ValueError("Image file is empty")

    try:
        content = extract_text_from_image_file(
            path,
            language=language,
            psm=psm,
        )

        if not isinstance(content, str):
            raise TypeError("OCR service returned an invalid result")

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
            f"Unable to extract text from image '{path.name}': {exc}"
        ) from exc
