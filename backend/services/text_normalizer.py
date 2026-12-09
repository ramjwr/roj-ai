
from copy import deepcopy
import re
import unicodedata


CONTENT_FIELDS = (
    "content",
    "text",
    "full_text",
    "transcript",
    "body",
    "normalized_text",
    "normalized_content",
)

STRUCTURED_COLLECTIONS = (
    "pages",
    "chapters",
    "sheets",
    "slides",
    "segments",
    "messages",
    "records",
)

DOCUMENT_METADATA_FIELDS = (
    "title",
    "document_title",
    "author",
    "authors",
    "subject",
    "description",
    "doi",
    "journal",
    "publisher",
    "publication_date",
    "year",
    "language",
    "keywords",
    "abstract",
    "source",
)


def normalize_text(text: str) -> str:
    """Normalize Unicode text while preserving meaningful structure."""
    if not isinstance(text, str):
        return ""

    text = unicodedata.normalize("NFC", text)
    text = text.replace("\x00", "")
    text = text.replace("\r\n", "\n").replace("\r", "\n")

    lines = []

    for line in text.split("\n"):
        line = re.sub(r"[ \t]+", " ", line).strip()
        lines.append(line)

    text = "\n".join(lines)
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()


def _normalize_content_fields(item: dict) -> dict:
    """Preserve original fields and add normalized content."""
    result = deepcopy(item)

    for field in CONTENT_FIELDS:
        value = result.get(field)

        if isinstance(value, str):
            result.setdefault(
                f"original_{field}",
                value,
            )
            result[f"normalized_{field}"] = normalize_text(value)

    return result


def _normalize_collection(items, collection_name: str) -> list:
    """Normalize collection items without silently dropping data."""
    if not isinstance(items, list):
        raise ValueError(f"{collection_name} must be a list")

    normalized = []

    for item in items:
        if isinstance(item, dict):
            normalized.append(
                _normalize_content_fields(item)
            )

        elif isinstance(item, str):
            normalized.append({
                "content": item,
                "original_content": item,
                "normalized_content": normalize_text(item),
            })

        elif isinstance(item, list):
            cells = [
                str(value) if value is not None else ""
                for value in item
            ]

            content = " | ".join(cells)

            normalized.append({
                "cells": deepcopy(item),
                "content": content,
                "original_content": content,
                "normalized_content": normalize_text(content),
            })

        else:
            # Preserve numbers, booleans, None, and other values.
            normalized.append(deepcopy(item))

    return normalized


def _normalize_rows(rows) -> list:
    """Normalize spreadsheet rows while preserving their structure."""
    if not isinstance(rows, list):
        raise ValueError("Spreadsheet sheet rows must be a list")

    normalized_rows = []

    for index, row in enumerate(rows, start=1):
        if isinstance(row, dict):
            normalized_rows.append(
                _normalize_content_fields(row)
            )

        elif isinstance(row, list):
            cells = [
                str(value) if value is not None else ""
                for value in row
            ]

            content = " | ".join(cells)

            normalized_rows.append({
                "row_number": index,
                "cells": deepcopy(row),
                "content": content,
                "original_content": content,
                "normalized_content": normalize_text(content),
            })

        else:
            normalized_rows.append(deepcopy(row))

    return normalized_rows


def normalize_document(document) -> dict:
    """
    Normalize parser output while preserving its original structure.

    Supported inputs:
        dict, list, str

    Supported collections:
        pages, chapters, sheets, slides,
        segments, messages, records
    """
    if isinstance(document, str):
        content = normalize_text(document)

        return {
            "file_type": "text",
            "content": document,
            "original_content": document,
            "normalized_content": content,
            "pages": [{
                "page_number": 1,
                "content": document,
                "original_content": document,
                "normalized_content": content,
            }],
        }

    if isinstance(document, list):
        document = {
            "pages": document,
        }

    if not isinstance(document, dict):
        raise TypeError(
            "Document must be a dictionary, list, or string"
        )

    result = deepcopy(document)

    # Normalize top-level text fields.
    for field in CONTENT_FIELDS:
        value = document.get(field)

        if isinstance(value, str):
            result.setdefault(
                f"original_{field}",
                value,
            )
            result[f"normalized_{field}"] = normalize_text(value)

    # Normalize structured collections.
    for collection_name in STRUCTURED_COLLECTIONS:
        if collection_name not in document:
            continue

        result[collection_name] = _normalize_collection(
            document[collection_name],
            collection_name,
        )

    # Normalize spreadsheet rows separately.
    if isinstance(result.get("sheets"), list):
        for index, sheet in enumerate(result["sheets"]):
            if not isinstance(sheet, dict):
                continue

            rows = sheet.get("rows", [])

            if rows is None:
                rows = []

            sheet["rows"] = _normalize_rows(rows)

    return result


def normalize_chapters(ebook: dict) -> dict:
    """Normalize EPUB chapters while preserving metadata."""
    if not isinstance(ebook, dict):
        raise TypeError("Ebook must be a dictionary")

    return normalize_document(ebook)


def normalize_spreadsheet(spreadsheet: dict) -> dict:
    """Normalize spreadsheet sheets and rows."""
    if not isinstance(spreadsheet, dict):
        raise TypeError("Spreadsheet must be a dictionary")

    return normalize_document(spreadsheet)


def _get_document_metadata(document: dict) -> dict:
    """Collect useful document-level metadata."""
    metadata = {}

    existing_metadata = document.get("metadata")

    if isinstance(existing_metadata, dict):
        metadata.update(deepcopy(existing_metadata))

    for field in DOCUMENT_METADATA_FIELDS:
        value = document.get(field)

        if value is not None and value != "":
            metadata.setdefault(field, deepcopy(value))

    return metadata


def _merge_metadata(document_metadata: dict, unit_metadata=None) -> dict:
    """Combine document metadata with unit-specific metadata."""
    metadata = deepcopy(document_metadata)

    if isinstance(unit_metadata, dict):
        for key, value in unit_metadata.items():
            if value is not None and value != "":
                metadata[key] = deepcopy(value)

    return metadata


def extract_document_units(document: dict) -> list[dict]:
    """
    Return normalized content units with their source metadata.

    This function does not chunk text.
    It prepares structured units for the retrieval pipeline.
    """
    if not isinstance(document, dict):
        raise TypeError("Document must be a dictionary")

    filename = document.get("filename")
    file_type = str(document.get("file_type", "")).lower()

    document_metadata = _get_document_metadata(document)
    units = []

    def add_unit(
        content,
        source_type,
        source_index=None,
        metadata=None,
    ):
        if not isinstance(content, str):
            return

        content = normalize_text(content)

        if not content:
            return

        unit_metadata = {
            "filename": filename,
            "file_type": file_type,
        }

        unit_metadata.update(
            _merge_metadata(document_metadata, metadata)
        )

        units.append({
            "content": content,
            "source_type": source_type,
            "source_index": source_index,
            "metadata": unit_metadata,
        })

    # Page-based documents.
    pages = document.get("pages", [])

    if isinstance(pages, list):
        for index, page in enumerate(pages, start=1):
            if not isinstance(page, dict):
                continue

            # Presentation parsers may represent slides as pages.
            source_type = (
                "slide"
                if file_type in {"ppt", "pptx", "odp"}
                else "page"
            )

            source_index = page.get(
                "slide_number"
                if source_type == "slide"
                else "page_number",
                index,
            )

            add_unit(
                page.get("normalized_content")
                or page.get("content")
                or page.get("normalized_text")
                or page.get("text"),
                source_type,
                source_index,
                {
                    "page_number": page.get("page_number"),
                    "slide_number": page.get("slide_number"),
                    "section_title": page.get("title"),
                },
            )

    # EPUB chapters.
    chapters = document.get("chapters", [])

    if isinstance(chapters, list):
        for index, chapter in enumerate(chapters, start=1):
            if not isinstance(chapter, dict):
                continue

            add_unit(
                chapter.get("normalized_content")
                or chapter.get("content")
                or chapter.get("normalized_text")
                or chapter.get("text"),
                "chapter",
                chapter.get("chapter_number", index),
                {
                    "chapter_title": chapter.get("title"),
                },
            )

    # Explicit presentation slides.
    slides = document.get("slides", [])

    if isinstance(slides, list):
        for index, slide in enumerate(slides, start=1):
            if not isinstance(slide, dict):
                continue

            add_unit(
                slide.get("normalized_content")
                or slide.get("content")
                or slide.get("normalized_text")
                or slide.get("text"),
                "slide",
                slide.get("slide_number", index),
                {
                    "slide_title": slide.get("title"),
                },
            )

    # Spreadsheet sheets and individual rows.
    sheets = document.get("sheets", [])

    if isinstance(sheets, list):
        for sheet_index, sheet in enumerate(sheets, start=1):
            if not isinstance(sheet, dict):
                continue

            sheet_name = sheet.get(
                "sheet_name",
                f"Sheet {sheet_index}",
            )

            rows = sheet.get("rows", [])

            valid_rows = (
                rows
                if isinstance(rows, list)
                else []
            )

            formatted_rows = []
            for row_index, row in enumerate(valid_rows, start=1):
                if not isinstance(row, dict):
                    continue

                content = (
                    row.get("normalized_content")
                    or row.get("content")
                    or row.get("normalized_text")
                    or row.get("text")
                )

                if not isinstance(content, str) or not content.strip():
                    cells = row.get("cells")
                    if isinstance(cells, list):
                        content = " | ".join(
                            str(value) if value is not None else ""
                            for value in cells
                        )

                if isinstance(content, str) and content.strip():
                    row_num = row.get("row_number", row_index)
                    formatted_rows.append((row_num, content.strip()))

            # Group rows into batches so spreadsheets keep column headers
            # and row ranges without creating hundreds of tiny 1-row chunks.
            batch_size = 25
            row_units_added = 0
            header_line = (
                f"Columns: {formatted_rows[0][1]}"
                if formatted_rows
                else ""
            )

            for start_idx in range(0, len(formatted_rows), batch_size):
                batch = formatted_rows[start_idx:start_idx + batch_size]
                start_row = batch[0][0]
                end_row = batch[-1][0]
                row_label = (
                    f"{start_row}"
                    if start_row == end_row
                    else f"{start_row}-{end_row}"
                )

                lines = []
                if start_idx > 0 and header_line:
                    lines.append(header_line)
                for r_num, r_text in batch:
                    lines.append(f"[Row {r_num}] {r_text}")

                before_count = len(units)
                add_unit(
                    "\n".join(lines),
                    "spreadsheet_row",
                    start_row,
                    {
                        "sheet_name": sheet_name,
                        "row_number": row_label,
                    },
                )
                if len(units) > before_count:
                    row_units_added += 1

            # Use sheet-level content only when no row produced a unit.
            if row_units_added == 0:
                add_unit(
                    sheet.get("normalized_content")
                    or sheet.get("content")
                    or sheet.get("normalized_text")
                    or sheet.get("text"),
                    "spreadsheet",
                    sheet_index,
                    {
                        "sheet_name": sheet_name,
                    },
                )

    # Timestamped audio/video transcription segments.
    segments = document.get("segments", [])

    if isinstance(segments, list):
        for index, segment in enumerate(segments, start=1):
            if not isinstance(segment, dict):
                continue

            add_unit(
                segment.get("normalized_text")
                or segment.get("text")
                or segment.get("normalized_content")
                or segment.get("content"),
                "media_segment",
                segment.get("segment_number", index),
                {
                    "start": segment.get("start"),
                    "end": segment.get("end"),
                },
            )

    # Email messages and message-based sources.
    messages = document.get("messages", [])

    if isinstance(messages, list):
        for index, message in enumerate(messages, start=1):
            if not isinstance(message, dict):
                continue

            add_unit(
                message.get("normalized_content")
                or message.get("content")
                or message.get("normalized_text")
                or message.get("text")
                or message.get("body"),
                "message",
                message.get("message_number", index),
                {
                    "subject": message.get("subject"),
                    "sender": message.get("sender"),
                    "from": message.get("from"),
                    "date": message.get("date"),
                },
            )

    # Generic structured records.
    records = document.get("records", [])

    if isinstance(records, list):
        for index, record in enumerate(records, start=1):
            if isinstance(record, dict):
                content = (
                    record.get("normalized_content")
                    or record.get("content")
                    or record.get("normalized_text")
                    or record.get("text")
                    or record.get("body")
                )

                if not isinstance(content, str) or not content.strip():
                    content = "\n".join(
                        f"{key}: {value}"
                        for key, value in record.items()
                        if not isinstance(value, (dict, list))
                        and value is not None
                    )

                add_unit(
                    content,
                    "record",
                    record.get("record_number", index),
                    {
                        key: value
                        for key, value in record.items()
                        if key not in CONTENT_FIELDS
                        and not isinstance(value, (dict, list))
                    },
                )

            elif isinstance(record, str):
                add_unit(
                    record,
                    "record",
                    index,
                )

    # Fallback for parsers returning a single text field.
    if not units:
        for field in CONTENT_FIELDS:
            value = (
                document.get(f"normalized_{field}")
                or document.get(field)
            )

            if isinstance(value, str) and value.strip():
                add_unit(
                    value,
                    "document",
                    1,
                )
                break

    return units
