
import math
import re
import unicodedata
from collections import Counter


DEFAULT_CHUNK_SIZE = 1800
DEFAULT_CHUNK_OVERLAP = 250
DEFAULT_TOP_K = 6
MAX_CONTEXT_CHARS = 12000

WORD_PATTERN = re.compile(r"[^\W_]+", re.UNICODE)

SENTENCE_ENDINGS = re.compile(
    r"(?<=[.!?؟。！？؛])\s+|\n+"
)


def normalize_text(text):
    """Normalize Unicode while preserving meaningful paragraph boundaries."""
    if text is None:
        return ""

    text = unicodedata.normalize("NFC", str(text))
    text = text.replace("\x00", "")
    text = text.replace("\r\n", "\n").replace("\r", "\n")

    lines = []

    for line in text.split("\n"):
        line = re.sub(r"[^\S\n]+", " ", line).strip()
        lines.append(line)

    text = "\n".join(lines)
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()


def tokenize(text):
    """Return normalized Unicode word tokens."""
    normalized = unicodedata.normalize(
        "NFC",
        str(text or ""),
    ).casefold()

    return WORD_PATTERN.findall(normalized)


def _split_sentences(text):
    """Split text while retaining sentence content."""
    text = normalize_text(text)

    if not text:
        return []

    parts = SENTENCE_ENDINGS.split(text)

    return [
        part.strip()
        for part in parts
        if part.strip()
    ]


def _split_long_text(text, max_chars):
    """Split oversized text into bounded pieces without dropping content."""
    text = text.strip()

    if len(text) <= max_chars:
        return [text] if text else []

    pieces = []
    remaining = text

    while len(remaining) > max_chars:
        boundary = remaining.rfind(" ", 0, max_chars + 1)

        if boundary < max_chars // 2:
            boundary = max_chars

        piece = remaining[:boundary].strip()

        if piece:
            pieces.append(piece)

        remaining = remaining[boundary:].strip()

    if remaining:
        pieces.append(remaining)

    return pieces


def _validate_chunk_settings(chunk_size, overlap):
    if not isinstance(chunk_size, int) or isinstance(chunk_size, bool):
        raise ValueError("chunk_size must be an integer")

    if chunk_size < 100:
        raise ValueError("chunk_size must be at least 100")

    if not isinstance(overlap, int) or isinstance(overlap, bool):
        raise ValueError("overlap must be an integer")

    if overlap < 0:
        raise ValueError("overlap must be non-negative")

    if overlap >= chunk_size:
        raise ValueError("overlap must be smaller than chunk_size")


def _build_text_chunks(
    text,
    chunk_size=DEFAULT_CHUNK_SIZE,
    overlap=DEFAULT_CHUNK_OVERLAP,
):
    """Build chunks while preserving sentence and paragraph boundaries."""
    _validate_chunk_settings(chunk_size, overlap)

    text = normalize_text(text)

    if not text:
        return []

    sentences = _split_sentences(text)

    if not sentences:
        sentences = [text]

    chunks = []
    current = ""

    def flush():
        nonlocal current

        content = current.strip()

        if content:
            chunks.append(content)

        current = ""

    for sentence in sentences:
        sentence_parts = _split_long_text(
            sentence,
            chunk_size,
        )

        for part in sentence_parts:
            candidate = (
                f"{current}\n{part}".strip()
                if current
                else part
            )

            if len(candidate) <= chunk_size:
                current = candidate
                continue

            flush()

            if overlap and chunks:
                previous = chunks[-1]
                overlap_text = previous[-overlap:].strip()

                current = (
                    overlap_text + "\n"
                    if overlap_text
                    else ""
                )

            candidate = (
                f"{current}{part}".strip()
                if current
                else part
            )

            if len(candidate) <= chunk_size:
                current = candidate
                continue

            pieces = _split_long_text(
                candidate,
                chunk_size,
            )

            for piece in pieces[:-1]:
                if piece:
                    chunks.append(piece)

            current = pieces[-1] if pieces else ""

    flush()

    return [
        chunk
        for chunk in chunks
        if chunk.strip()
    ]


def chunk_text(
    text,
    chunk_size=DEFAULT_CHUNK_SIZE,
    overlap=DEFAULT_CHUNK_OVERLAP,
):
    """Split plain text into searchable chunks."""
    return _build_text_chunks(
        text,
        chunk_size=chunk_size,
        overlap=overlap,
    )


def _metadata_value(metadata, *keys):
    """Return the first available non-empty metadata value."""
    if not isinstance(metadata, dict):
        return None

    for key in keys:
        value = metadata.get(key)

        if value is not None and value != "":
            return value

    return None


def _copy_unit_metadata(unit):
    """Collect unit metadata without losing parser-specific fields."""
    if not isinstance(unit, dict):
        return {}

    raw_metadata = unit.get("metadata")

    metadata = (
        dict(raw_metadata)
        if isinstance(raw_metadata, dict)
        else {}
    )

    reserved_keys = {
        "content",
        "text",
        "full_text",
        "normalized_content",
        "normalized_text",
        "original_content",
        "original_text",
        "metadata",
    }

    for key, value in unit.items():
        if key not in reserved_keys:
            metadata.setdefault(key, value)

    return metadata


def chunk_units(
    units,
    chunk_size=DEFAULT_CHUNK_SIZE,
    overlap=DEFAULT_CHUNK_OVERLAP,
    document_id=None,
    filename=None,
    language="unknown",
):
    """
    Convert extracted document units into searchable chunks.

    Each resulting chunk preserves:
    - Document-level metadata
    - Unit-level metadata
    - Original source location
    - Chunk position within its source unit
    """
    _validate_chunk_settings(chunk_size, overlap)

    if not isinstance(units, (list, tuple)):
        raise TypeError("units must be a list or tuple")

    results = []
    global_index = 0

    for unit_index, unit in enumerate(units):
        if isinstance(unit, str):
            content = unit
            metadata = {}

        elif isinstance(unit, dict):
            content = (
                unit.get("content")
                or unit.get("normalized_content")
                or unit.get("text")
                or unit.get("normalized_text")
                or unit.get("full_text")
                or ""
            )

            metadata = _copy_unit_metadata(unit)

        else:
            continue

        content = normalize_text(content)

        if not content:
            continue

        metadata.setdefault("document_id", document_id)
        metadata.setdefault("filename", filename)
        metadata.setdefault("language", language)

        metadata["unit_index"] = unit_index

        unit_chunks = _build_text_chunks(
            content,
            chunk_size=chunk_size,
            overlap=overlap,
        )

        for local_index, chunk in enumerate(unit_chunks):
            page_number = _metadata_value(
                metadata,
                "page_number",
                "page",
            )

            results.append({
                "chunk_index": global_index,
                "content": chunk,
                "page_number": page_number,
                "metadata": {
                    **metadata,
                    "unit_chunk_index": local_index,
                },
            })

            global_index += 1

    return results


def chunk_pages(
    pages,
    chunk_size=DEFAULT_CHUNK_SIZE,
    overlap=DEFAULT_CHUNK_OVERLAP,
    document_id=None,
    filename=None,
    language="unknown",
):
    """Compatibility helper for page-based documents."""
    return chunk_units(
        units=pages,
        chunk_size=chunk_size,
        overlap=overlap,
        document_id=document_id,
        filename=filename,
        language=language,
    )


def _average_document_length(documents):
    lengths = [
        len(tokenize(document.get("content", "")))
        for document in documents
    ]

    if not lengths:
        return 1.0

    return max(
        sum(lengths) / len(lengths),
        1.0,
    )


def _document_frequency(documents):
    """Count how many chunks contain each unique term."""
    frequencies = Counter()

    for document in documents:
        terms = set(
            tokenize(document.get("content", ""))
        )

        frequencies.update(terms)

    return frequencies


def _score_chunk(
    query_tokens,
    document,
    document_frequencies,
    total_documents,
    average_length,
):
    """Score a chunk using a BM25-style lexical relevance function."""
    if not query_tokens:
        return 0.0

    document_tokens = tokenize(
        document.get("content", "")
    )

    if not document_tokens:
        return 0.0

    term_frequencies = Counter(document_tokens)
    document_length = len(document_tokens)

    k1 = 1.5
    b = 0.75
    score = 0.0

    unique_query_terms = set(query_tokens)

    for term in unique_query_terms:
        frequency = term_frequencies.get(term, 0)

        if frequency == 0:
            continue

        document_frequency = document_frequencies.get(
            term,
            0,
        )

        inverse_frequency = math.log(
            1.0
            + (
                total_documents - document_frequency + 0.5
            )
            / (
                document_frequency + 0.5
            )
        )

        length_factor = (
            frequency * (k1 + 1)
        ) / (
            frequency
            + k1 * (
                1 - b
                + b * document_length / average_length
            )
        )

        score += inverse_frequency * length_factor

    # Reward exact multi-word phrase matches.
    query_text = " ".join(query_tokens)
    document_text = " ".join(document_tokens)

    if len(query_tokens) > 1 and query_text in document_text:
        score *= 1.5

    return score


def retrieve_relevant_chunks(
    query,
    chunks,
    top_k=DEFAULT_TOP_K,
):
    """
    Retrieve the most relevant chunks for a query.

    Returns copies of original chunks and preserves their metadata.
    """
    if not isinstance(query, str) or not query.strip():
        return []

    if not isinstance(chunks, (list, tuple)):
        return []

    if not isinstance(top_k, int) or isinstance(top_k, bool):
        raise ValueError("top_k must be a positive integer")

    if top_k <= 0:
        raise ValueError("top_k must be a positive integer")

    valid_chunks = [
        chunk
        for chunk in chunks
        if isinstance(chunk, dict)
        and normalize_text(chunk.get("content", ""))
    ]

    if not valid_chunks:
        return []

    query_tokens = tokenize(query)

    if not query_tokens:
        return []

    frequencies = _document_frequency(valid_chunks)
    average_length = _average_document_length(valid_chunks)
    total_documents = len(valid_chunks)

    scored = []

    for original_index, chunk in enumerate(valid_chunks):
        score = _score_chunk(
            query_tokens=query_tokens,
            document=chunk,
            document_frequencies=frequencies,
            total_documents=total_documents,
            average_length=average_length,
        )

        if score <= 0:
            continue

        result = dict(chunk)
        result["relevance_score"] = round(score, 6)

        scored.append((
            score,
            original_index,
            result,
        ))

    scored.sort(
        key=lambda item: (-item[0], item[1])
    )

    return [
        item[2]
        for item in scored[:top_k]
    ]


def _format_source_details(chunk, metadata):
    """Build readable source references from available metadata."""
    source_details = []

    filename = (
        chunk.get("filename")
        or _metadata_value(
            metadata,
            "filename",
            "source_filename",
        )
    )

    if filename:
        source_details.append(f"File: {filename}")

    source_type = _metadata_value(
        metadata,
        "source_type",
        "unit_type",
    )

    page_number = (
        chunk.get("page_number")
        or _metadata_value(
            metadata,
            "page_number",
            "page",
        )
    )

    if source_type == "slide":
        slide_number = _metadata_value(
            metadata,
            "slide_number",
            "source_index",
        )

        if slide_number is not None:
            source_details.append(
                f"Slide: {slide_number}"
            )

    elif source_type == "chapter":
        chapter_number = _metadata_value(
            metadata,
            "chapter_number",
            "source_index",
        )

        if chapter_number is not None:
            source_details.append(
                f"Chapter: {chapter_number}"
            )

    elif page_number is not None:
        source_details.append(
            f"Page: {page_number}"
        )

    chapter_title = _metadata_value(
        metadata,
        "chapter_title",
        "section_title",
        "slide_title",
    )

    if chapter_title:
        source_details.append(
            f"Section: {chapter_title}"
        )

    sheet_name = _metadata_value(
        metadata,
        "sheet_name",
    )

    if sheet_name:
        source_details.append(
            f"Sheet: {sheet_name}"
        )

    row_number = _metadata_value(
        metadata,
        "row_number",
    )

    if row_number is not None:
        source_details.append(
            f"Row: {row_number}"
        )

    segment_number = _metadata_value(
        metadata,
        "segment_number",
    )

    if segment_number is not None:
        source_details.append(
            f"Segment: {segment_number}"
        )

    start = _metadata_value(metadata, "start")
    end = _metadata_value(metadata, "end")

    if start is not None:
        source_details.append(
            f"Start: {start}"
        )

    if end is not None:
        source_details.append(
            f"End: {end}"
        )

    message_subject = _metadata_value(
        metadata,
        "subject",
    )

    if message_subject:
        source_details.append(
            f"Subject: {message_subject}"
        )

    sender = _metadata_value(
        metadata,
        "sender",
        "from",
    )

    if sender:
        source_details.append(
            f"Sender: {sender}"
        )

    record_index = _metadata_value(
        metadata,
        "record_index",
    )

    if record_index is not None:
        source_details.append(
            f"Record: {record_index}"
        )

    return source_details


def format_context(
    chunks,
    max_chars=MAX_CONTEXT_CHARS,
):
    """
    Format retrieved chunks into a bounded context string.

    Source references are included whenever their metadata is available.
    """
    if not isinstance(chunks, (list, tuple)) or not chunks:
        return ""

    if not isinstance(max_chars, int) or isinstance(max_chars, bool):
        raise ValueError("max_chars must be a positive integer")

    if max_chars <= 0:
        raise ValueError("max_chars must be a positive integer")

    sections = []
    used_chars = 0

    for index, chunk in enumerate(chunks, start=1):
        if not isinstance(chunk, dict):
            continue

        content = normalize_text(
            chunk.get("content", "")
        )

        if not content:
            continue

        metadata = chunk.get("metadata") or {}

        if not isinstance(metadata, dict):
            metadata = {}

        source_details = _format_source_details(
            chunk,
            metadata,
        )

        source = (
            " | ".join(source_details)
            if source_details
            else "Source location unavailable"
        )

        section = (
            f"[Source {index}: {source}]\n"
            f"{content}"
        )

        separator_length = 2
        remaining = max_chars - used_chars

        if remaining <= 0:
            break

        if len(section) > remaining:
            if remaining > len(source) + 30:
                sections.append(
                    section[:remaining].rstrip()
                )

            break

        sections.append(section)

        used_chars += (
            len(section) + separator_length
        )

    return "\n\n".join(sections)

