from fastapi.responses import FileResponse
import logging
import re
import uuid
from functools import partial
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from starlette.concurrency import run_in_threadpool

from api.auth import get_current_user
from database.documents import (
    create_document,
    delete_document,
    get_document_by_id,
    get_user_documents,
    get_session_documents,
    save_document_chunks,
    update_document_status,
)
from database.memory import session_belongs_to_user
from services.file_parser import parse_file
from services.language_service import detect_language
from services.academic_context import chunk_units
from services.text_normalizer import (
    normalize_document,
    extract_document_units,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/documents", tags=["Documents"])

BASE_DIR = Path(__file__).resolve().parents[1]
UPLOAD_DIR = BASE_DIR / "uploads"

MAX_FILE_SIZE = 50 * 1024 * 1024
READ_BLOCK_SIZE = 1024 * 1024

ALLOWED_EXTENSIONS = {
    ".pdf", ".docx", ".doc", ".txt", ".rtf", ".odt",
    ".pptx", ".ppt", ".odp",
    ".xlsx", ".xls", ".csv", ".ods",
    ".epub", ".ipynb",
    ".tex", ".bib", ".ris", ".nbib",
    ".jats", ".nxml",
    ".eml", ".mbox",
    ".png", ".jpg", ".jpeg", ".tif", ".tiff",
    ".bmp", ".webp",
    ".mp3", ".wav", ".m4a",
    ".mp4", ".mov", ".avi",
    ".html", ".htm", ".md", ".markdown",
    ".json", ".xml", ".yaml", ".yml", ".toml",
}


def _safe_filename(filename: str) -> str:
    """Return a safe display filename."""
    name = Path(filename or "upload").name
    name = re.sub(r"[\x00-\x1f\x7f]", "", name)
    name = name.strip(" .")

    return name[:255] or "upload"


def _extract_text(value, depth=0):
    """Extract readable text from common parser result structures."""
    if depth > 12 or value is None:
        return ""

    if isinstance(value, str):
        return value.strip()

    if isinstance(value, (int, float, bool)):
        return ""

    if isinstance(value, list):
        parts = [
            _extract_text(item, depth + 1)
            for item in value
        ]
        return "\n\n".join(part for part in parts if part)

    if isinstance(value, dict):
        preferred_keys = (
            "content", "text", "full_text", "extracted_text",
            "body", "markdown", "source"
        )

        for key in preferred_keys:
            if key in value:
                result = _extract_text(value[key], depth + 1)
                if result:
                    return result

        parts = []

        for key in (
            "pages", "chapters", "sections", "slides",
            "sheets", "paragraphs", "blocks", "entries",
            "messages", "cells"
        ):
            if key in value:
                result = _extract_text(value[key], depth + 1)
                if result:
                    parts.append(result)

        return "\n\n".join(parts)

    return ""


def _extract_pages(parsed):
    """Preserve page numbers when the parser returns page-level data."""
    if not isinstance(parsed, dict):
        return []

    pages = parsed.get("pages")

    if not isinstance(pages, list):
        return []

    result = []

    for index, page in enumerate(pages, start=1):
        if isinstance(page, dict):
            content = _extract_text(page)
            page_number = page.get("page_number", index)
        else:
            content = _extract_text(page)
            page_number = index

        if content:
            result.append({
                "page_number": page_number,
                "content": content,
            })

    return result


def _build_chunks(parsed, text, document_id, filename):
    pages = _extract_pages(parsed)

    if pages:
        return chunk_pages(
            pages=pages,
            document_id=document_id,
            filename=filename,
        )

    return chunk_text(
        text=text,
        document_id=document_id,
        filename=filename,
    )



def _process_document(destination, document_id, user_id, filename):
    """
    Parse and process a document while preserving source metadata.
    """
    parsed = parse_file(
        str(destination),
        language="unknown",
    )

    if not isinstance(parsed, (dict, list, str)):
        raise ValueError("Unsupported parser result.")

    normalized = normalize_document(parsed)

    units = extract_document_units(normalized)

    if not units:
        raise ValueError(
            "No readable text could be extracted from this file."
        )

    extracted_text = "\n\n".join(
        unit["content"]
        for unit in units
        if isinstance(unit.get("content"), str)
    ).strip()

    if not extracted_text:
        raise ValueError(
            "No readable text could be extracted from this file."
        )

    detected_language = detect_language(extracted_text)

    chunks = chunk_units(
        units=units,
        document_id=document_id,
        filename=filename,
        language=detected_language,
    )

    if not chunks:
        raise ValueError(
            "No usable text chunks were generated."
        )

    for chunk in chunks:
        metadata = chunk.get("metadata")

        if not isinstance(metadata, dict):
            metadata = {}

        metadata["document_id"] = document_id
        metadata["filename"] = filename
        metadata["language"] = detected_language

        chunk["metadata"] = metadata

    saved_count = save_document_chunks(
        document_id=document_id,
        user_id=user_id,
        chunks=chunks,
    )

    if saved_count == 0:
        raise ValueError("No document chunks were saved.")

    return {
        "language": detected_language,
        "chunks_count": saved_count,
    }

    """
    Parse, normalize, detect language, chunk, and save a document.

    This function runs in a worker thread so CPU-heavy parsing
    does not block the asynchronous upload endpoint.
    """
    parsed = parse_file(
        str(destination),
        language="unknown",
    )

    if not isinstance(parsed, (dict, list, str)):
        raise ValueError("Unsupported parser result.")

    normalized = normalize_document(parsed)
    extracted_text = _extract_text(normalized)

    if not extracted_text:
        raise ValueError(
            "No readable text could be extracted from this file."
        )

    detected_language = detect_language(extracted_text)

    chunks = _build_chunks(
        parsed=normalized,
        text=extracted_text,
        document_id=document_id,
        filename=filename,
    )

    if not chunks:
        raise ValueError(
            "No usable text chunks were generated."
        )

    for chunk in chunks:
        metadata = chunk.get("metadata")

        if not isinstance(metadata, dict):
            metadata = {}

        metadata["language"] = detected_language
        metadata["document_id"] = document_id
        metadata["filename"] = filename

        chunk["metadata"] = metadata

    saved_count = save_document_chunks(
        document_id=document_id,
        user_id=user_id,
        chunks=chunks,
    )

    if saved_count == 0:
        raise ValueError("No document chunks were saved.")

    return {
        "language": detected_language,
        "chunks_count": saved_count,
    }


async def _save_upload(upload: UploadFile, destination: Path):
    """Stream an upload to disk while enforcing the size limit."""
    total_size = 0

    destination.parent.mkdir(parents=True, exist_ok=True)

    try:
        with destination.open("wb") as output:
            while True:
                block = await upload.read(READ_BLOCK_SIZE)

                if not block:
                    break

                total_size += len(block)

                if total_size > MAX_FILE_SIZE:
                    raise HTTPException(
                        status_code=413,
                        detail="File exceeds the 50 MB upload limit.",
                    )

                output.write(block)

    except Exception:
        destination.unlink(missing_ok=True)
        raise

    if total_size == 0:
        destination.unlink(missing_ok=True)
        raise HTTPException(
            status_code=400,
            detail="The uploaded file is empty.",
        )

    return total_size


@router.post("/upload")
async def upload_document(
    file: UploadFile = File(...),
    session_id: str | None = Form(default=None),
    user=Depends(get_current_user),
):
    user_id = user["id"]

    original_filename = _safe_filename(file.filename)
    extension = Path(original_filename).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=415,
            detail="This file type is not supported.",
        )

    if session_id:
        if not session_belongs_to_user(session_id, user_id):
            raise HTTPException(
                status_code=404,
                detail="Session not found.",
            )

    storage_name = f"{uuid.uuid4().hex}{extension}"
    destination = UPLOAD_DIR / str(user_id) / storage_name

    document_id = None

    try:
        await _save_upload(file, destination)

        document_id = create_document(
            user_id=user_id,
            filename=original_filename,
            file_type=extension.lstrip("."),
            file_path=destination,
            session_id=session_id,
        )

        update_document_status(
            document_id,
            user_id,
            "processing",
        )

        processing_result = await run_in_threadpool(
            partial(
                _process_document,
                destination=destination,
                document_id=document_id,
                user_id=user_id,
                filename=original_filename,
            )
        )

        return {
            "success": True,
            "document_id": document_id,
            "filename": original_filename,
            "file_type": extension.lstrip("."),
            "language": processing_result["language"],
            "chunks_count": processing_result["chunks_count"],
            "status": "processed",
            "session_id": session_id,
        }

    except HTTPException:
        raise

    except Exception as exc:
        logger.exception(
            "Document processing failed. document_id=%s",
            document_id,
        )

        if document_id is not None:
            try:
                update_document_status(
                    document_id,
                    user_id,
                    "failed",
                )
            except Exception:
                logger.exception(
                    "Failed to update document status."
                )

        raise HTTPException(
            status_code=422,
            detail=(
                "The file could not be processed. "
                "Check its format and contents."
            ),
        ) from exc

    finally:
        await file.close()


@router.get("/")
def list_documents(user=Depends(get_current_user)):
    return {
        "documents": get_user_documents(user["id"])
    }


@router.get("/session/{session_id}")
def list_session_documents(
    session_id: str,
    user=Depends(get_current_user),
):
    if not session_belongs_to_user(session_id, user["id"]):
        raise HTTPException(
            status_code=404,
            detail="Session not found.",
        )

    return {
        "documents": get_session_documents(
            session_id,
            user["id"],
        )
    }
@router.get("/{document_id}/download")
def download_document(
    document_id: int,
    user=Depends(get_current_user),
):
    document = get_document_by_id(
        document_id,
        user["id"],
    )

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found.",
        )

    file_path = Path(document["file_path"])

    try:
        resolved_path = file_path.resolve()
        resolved_path.relative_to((UPLOAD_DIR / str(user["id"])).resolve())
    except (ValueError, OSError):
        logger.warning(
            "Refusing download from unsafe file path. "
            "document_id=%s",
            document_id,
        )
        raise HTTPException(
            status_code=403,
            detail="Access to this file is not allowed.",
        )

    if not resolved_path.is_file():
        raise HTTPException(
            status_code=404,
            detail="Document file not found.",
        )

    return FileResponse(
        path=resolved_path,
        filename=document["filename"],
        media_type="application/octet-stream",
    )

@router.delete("/{document_id}")
def remove_document(
    document_id: int,
    user=Depends(get_current_user),
):
    document = get_document_by_id(
        document_id,
        user["id"],
    )

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found.",
        )

    file_path = Path(document["file_path"])

    try:
        resolved_path = file_path.resolve()
        resolved_path.relative_to((UPLOAD_DIR / str(user["id"])).resolve())
    except (ValueError, OSError):
        logger.warning(
            "Refusing to delete document with unsafe file path. "
            "document_id=%s",
            document_id,
        )
        raise HTTPException(
            status_code=500,
            detail="The document file path is invalid.",
        )

    deleted = delete_document(
        document_id,
        user["id"],
    )

    if not deleted:
        raise HTTPException(
            status_code=404,
            detail="Document not found.",
        )

    try:
        resolved_path.unlink(missing_ok=True)
    except OSError:
        logger.exception(
            "Could not remove document file. document_id=%s",
            document_id,
        )

    return {
        "success": True,
        "message": "Document deleted successfully.",
    }
