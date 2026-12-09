
from io import BytesIO
from pathlib import Path
import os
import shutil

import fitz
import pytesseract
from PIL import Image, ImageOps


# Tesseract executable configuration
DEFAULT_TESSERACT_PATH = (
    r"C:\Program Files\Tesseract-OCR\tesseract.exe"
)

configured_path = (
    os.getenv("TESSERACT_CMD", "").strip()
    or DEFAULT_TESSERACT_PATH
)

if Path(configured_path).is_file():
    pytesseract.pytesseract.tesseract_cmd = configured_path
elif shutil.which(configured_path):
    pytesseract.pytesseract.tesseract_cmd = configured_path
else:
    # Keep the configured value so the availability check
    # can report a clear error when OCR is requested.
    pytesseract.pytesseract.tesseract_cmd = configured_path


# OCR language configuration
OCR_LANGUAGES = {
    "arabic": "ara+eng",
    "english": "eng",
    "sorani": "ckbLayer+eng",
    "kurmanji": "kmr+eng",
    "unknown": "ara+eng+ckbLayer+ckb+kmr",
}

DEFAULT_PSM = 6
DEFAULT_PDF_DPI = 300

MIN_PDF_DPI = 72
MAX_PDF_DPI = 600
MIN_PSM = 0
MAX_PSM = 13


def _ensure_tesseract_available():
    """Check whether the Tesseract executable is available."""
    executable = pytesseract.pytesseract.tesseract_cmd

    if Path(executable).is_file() or shutil.which(executable):
        return

    raise RuntimeError(
        "Tesseract OCR was not found. Install Tesseract OCR or "
        "set the TESSERACT_CMD environment variable."
    )


def _validate_psm(psm: int) -> int:
    """Validate Tesseract Page Segmentation Mode."""
    if isinstance(psm, bool):
        raise ValueError("PSM must be an integer between 0 and 13")

    try:
        psm = int(psm)
    except (TypeError, ValueError) as exc:
        raise ValueError(
            "PSM must be an integer between 0 and 13"
        ) from exc

    if not MIN_PSM <= psm <= MAX_PSM:
        raise ValueError("PSM must be between 0 and 13")

    return psm


def _validate_dpi(dpi: int) -> int:
    """Validate PDF rendering resolution."""
    if isinstance(dpi, bool):
        raise ValueError("DPI must be an integer between 72 and 600")

    try:
        dpi = int(dpi)
    except (TypeError, ValueError) as exc:
        raise ValueError(
            "DPI must be an integer between 72 and 600"
        ) from exc

    if not MIN_PDF_DPI <= dpi <= MAX_PDF_DPI:
        raise ValueError("DPI must be between 72 and 600")

    return dpi


def get_ocr_language(language: str = "unknown") -> str:
    """Return the configured Tesseract language combination."""
    language = (language or "unknown").strip().lower()

    return OCR_LANGUAGES.get(
        language,
        OCR_LANGUAGES["unknown"]
    )


def _prepare_image(image: Image.Image) -> Image.Image:
    """Prepare an image for OCR without changing the source image."""
    image = ImageOps.exif_transpose(image)
    return image.convert("RGB")



def _validate_ocr_languages(language_string: str, allow_partial: bool = False) -> str:
    """Validate requested Tesseract languages and return the usable configuration."""
    _ensure_tesseract_available()

    try:
        installed_languages = set(
            pytesseract.get_languages(config="")
        )
    except pytesseract.TesseractError as exc:
        raise RuntimeError(
            "Unable to retrieve installed Tesseract languages."
        ) from exc

    requested_languages = language_string.split("+")
    available_languages = []
    for lang in requested_languages:
        if lang in installed_languages:
            available_languages.append(lang)
        elif lang == "ckbLayer" and "ckb" in installed_languages:
            available_languages.append("ckb")
        elif lang == "ckb" and "ckbLayer" in installed_languages:
            available_languages.append("ckbLayer")

    # Deduplicate while preserving order
    available_languages = list(dict.fromkeys(available_languages))
    missing_languages = set(requested_languages) - set(available_languages) - (
        {"ckbLayer"} if "ckb" in installed_languages else set()
    ) - (
        {"ckb"} if "ckbLayer" in installed_languages else set()
    )

    if allow_partial:
        if not available_languages:
            raise RuntimeError(
                "No suitable Tesseract language data is installed. "
                "Install at least one of: "
                f"{', '.join(requested_languages)}."
            )
        return "+".join(available_languages)

    if missing_languages:
        missing = ", ".join(sorted(missing_languages))
        raise RuntimeError(
            f"Missing Tesseract language data: {missing}. "
            "Install the required traineddata files."
        )

    return "+".join(available_languages)



def extract_text_from_image(
    image: Image.Image,
    language: str = "unknown",
    psm: int = DEFAULT_PSM
) -> str:
    """
    Extract text from a PIL image.

    Supported language values:
        arabic, english, sorani, kurmanji, unknown
    """
    if not isinstance(image, Image.Image):
        raise TypeError("Expected a PIL Image object")

    psm = _validate_psm(psm)
    lang = get_ocr_language(language)

    lang = _validate_ocr_languages( lang,allow_partial=(language or "unknown").strip().lower() == "unknown")

    prepared_image = _prepare_image(image)
    config = f"--oem 3 --psm {psm}"

    try:
        return pytesseract.image_to_string(
            prepared_image,
            lang=lang,
            config=config
        ).strip()
    except pytesseract.TesseractError as exc:
        raise RuntimeError(
            f"Tesseract OCR failed for language configuration: {lang}"
        ) from exc


def extract_text_from_image_file(
    image_path: str | Path,
    language: str = "unknown",
    psm: int = DEFAULT_PSM
) -> str:
    """Extract text from an image file."""
    path = Path(image_path)

    if not path.exists() or not path.is_file():
        raise FileNotFoundError(f"Image file not found: {path}")

    try:
        with Image.open(path) as image:
            return extract_text_from_image(
                image=image,
                language=language,
                psm=psm
            )
    except OSError as exc:
        raise ValueError(
            f"Unable to read image file: {path.name}"
        ) from exc


def extract_text_from_pdf_page(
    page: fitz.Page,
    language: str = "unknown",
    psm: int = DEFAULT_PSM,
    dpi: int = DEFAULT_PDF_DPI
) -> str:
    """
    Render a PyMuPDF PDF page as an image and extract its text.
    Intended for scanned pages or pages requiring OCR.
    """
    if not isinstance(page, fitz.Page):
        raise TypeError("Expected a PyMuPDF Page object")

    dpi = _validate_dpi(dpi)

    pixmap = page.get_pixmap(
        dpi=dpi,
        colorspace=fitz.csRGB,
        alpha=False
    )

    image_bytes = pixmap.tobytes("png")

    with Image.open(BytesIO(image_bytes)) as image:
        return extract_text_from_image(
            image=image,
            language=language,
            psm=psm
        )


def extract_text_from_pdf(
    pdf_path: str | Path,
    language: str = "unknown",
    psm: int = DEFAULT_PSM,
    dpi: int = DEFAULT_PDF_DPI
) -> list[dict]:
    """
    Extract OCR text from every page of a PDF.

    Returns:
        [
            {
                "page_number": int,
                "content": str,
                "extraction_method": "ocr"
            }
        ]
    """
    path = Path(pdf_path)

    if not path.exists() or not path.is_file():
        raise FileNotFoundError(f"PDF file not found: {path}")

    if path.suffix.lower() != ".pdf":
        raise ValueError("Expected a PDF file")

    _validate_psm(psm)
    _validate_dpi(dpi)

    pages = []

    try:
        with fitz.open(path) as pdf:
            for index, page in enumerate(pdf):
                content = extract_text_from_pdf_page(
                    page=page,
                    language=language,
                    psm=psm,
                    dpi=dpi
                )

                pages.append({
                    "page_number": index + 1,
                    "content": content,
                    "extraction_method": "ocr"
                })
    except fitz.FileDataError as exc:
        raise ValueError(
            f"Unable to read PDF file: {path.name}"
        ) from exc

    return pages
