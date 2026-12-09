
import re
import xml.etree.ElementTree as ET
from pathlib import Path


MAX_FILE_SIZE = 50 * 1024 * 1024
MAX_OUTPUT_CHARS = 5_000_000

BLOCK_ELEMENTS = {
    "p",
    "title",
    "sec",
    "fig",
    "table-wrap",
    "list",
    "boxed-text",
    "disp-formula",
    "def-list",
    "statement",
    "supplementary-material",
}

IGNORED_ELEMENTS = {
    "permissions",
    "history",
    "custom-meta-group",
}


def parse_jats_file(file_path):
    """
    Extract structured academic content from a JATS XML file.
    XML content is parsed as data and never executed.
    """

    path = Path(file_path)

    if not path.exists() or not path.is_file():
        raise FileNotFoundError("JATS file not found")

    if path.suffix.lower() not in {".jats", ".nxml", ".xml"}:
        raise ValueError("Unsupported JATS file format")

    if path.stat().st_size > MAX_FILE_SIZE:
        raise ValueError("JATS file exceeds the maximum allowed size")

    try:
        raw_content = path.read_bytes()

        # Reject DTD and entity declarations.
        if re.search(
            rb"<!\s*(DOCTYPE|ENTITY)\b",
            raw_content,
            flags=re.IGNORECASE,
        ):
            raise ValueError(
                "DTD and XML entity declarations are not allowed"
            )

        root = ET.fromstring(raw_content)

    except ET.ParseError as exc:
        raise ValueError("Invalid JATS XML document") from exc

    title = _first_text(root, "article-title")
    journal = _first_text(root, "journal-title")
    article_type = _get_article_type(root)
    doi = _extract_doi(root)
    abstract = _extract_abstract(root)
    authors = _extract_authors(root)
    keywords = _extract_keywords(root)
    body = _extract_body(root)
    references = _extract_references(root)

    metadata = []

    if title:
        metadata.append(f"Article title: {title}")

    if article_type:
        metadata.append(f"Article type: {article_type}")

    if journal:
        metadata.append(f"Journal: {journal}")

    if doi:
        metadata.append(f"DOI: {doi}")

    if authors:
        metadata.append(
            "Authors:\n" + "\n".join(authors)
        )

    if keywords:
        metadata.append(
            "Keywords: " + "; ".join(keywords)
        )

    if abstract:
        metadata.append(
            "Abstract:\n" + abstract
        )

    if body:
        metadata.append(
            "Article body:\n" + body
        )

    if references:
        metadata.append(
            "References:\n" +
            "\n".join(
                f"[{index}] {reference}"
                for index, reference in enumerate(
                    references,
                    start=1,
                )
            )
        )

    content = "\n\n".join(metadata).strip()

    if not content:
        content = _clean_text(" ".join(root.itertext()))

    content = content[:MAX_OUTPUT_CHARS]

    return {
        "filename": path.name,
        "file_type": "jats",
        "total_pages": 1,
        "pages": [
            {
                "page_number": 1,
                "content": content,
            }
        ],
        "metadata": {
            "title": title,
            "journal": journal,
            "article_type": article_type,
            "doi": doi,
            "authors": authors,
            "keywords": keywords,
            "reference_count": len(references),
        },
    }


def _local_name(element):
    if not isinstance(element.tag, str):
        return ""

    return element.tag.split("}")[-1]


def _find_all(element, name):
    return [
        item
        for item in element.iter()
        if _local_name(item) == name
    ]


def _first_text(element, name):
    for item in _find_all(element, name):
        text = _element_text(item)

        if text:
            return text

    return ""


def _element_text(element):
    return _clean_text(" ".join(element.itertext()))


def _get_article_type(root):
    for element in _find_all(root, "article"):
        value = element.get("article-type")

        if value:
            return value.strip()

    return ""


def _extract_doi(root):
    for element in _find_all(root, "article-id"):
        if element.get("pub-id-type", "").lower() == "doi":
            value = _element_text(element)

            if value:
                return value

    return ""


def _extract_abstract(root):
    abstracts = _find_all(root, "abstract")
    parts = []

    for abstract in abstracts:
        text = _extract_container(abstract)

        if text and text not in parts:
            parts.append(text)

    return "\n\n".join(parts)


def _extract_authors(root):
    authors = []

    for contrib in _find_all(root, "contrib"):
        if contrib.get("contrib-type", "").lower() != "author":
            continue

        names = []

        for name in _find_all(contrib, "name"):
            given = _first_text(name, "given-names")
            surname = _first_text(name, "surname")
            prefix = _first_text(name, "prefix")
            suffix = _first_text(name, "suffix")

            full_name = " ".join(
                part
                for part in (prefix, given, surname, suffix)
                if part
            )

            if full_name:
                names.append(full_name)

        if not names:
            collab = _first_text(contrib, "collab")

            if collab:
                names.append(collab)

        affiliations = []

        for affiliation in _find_all(contrib, "aff"):
            text = _element_text(affiliation)

            if text and text not in affiliations:
                affiliations.append(text)

        if names:
            author = "; ".join(names)

            if affiliations:
                author += " — " + "; ".join(affiliations)

            authors.append(author)

    return list(dict.fromkeys(authors))


def _extract_keywords(root):
    keywords = []

    for keyword in _find_all(root, "kwd"):
        text = _element_text(keyword)

        if text and text not in keywords:
            keywords.append(text)

    return keywords


def _extract_body(root):
    bodies = _find_all(root, "body")

    parts = []

    for body in bodies:
        text = _extract_container(body)

        if text:
            parts.append(text)

    return "\n\n".join(parts)


def _extract_container(element):
    """
    Extract readable text recursively while preserving block structure.
    """

    parts = []

    def visit(node):
        name = _local_name(node)

        if name in IGNORED_ELEMENTS:
            return

        if name == "label":
            label = _element_text(node)

            if label:
                parts.append(label)

            return

        if name == "title":
            title = _element_text(node)

            if title:
                parts.append(title)

            return

        if name in {"graphic", "inline-graphic"}:
            alt = node.get("alt", "")

            if alt:
                parts.append(alt)

            return

        if name in {"xref", "ext-link"}:
            text = _element_text(node)

            if text:
                parts.append(text)

            return

        if name in BLOCK_ELEMENTS:
            block_parts = []

            if node.text and node.text.strip():
                block_parts.append(node.text.strip())

            for child in list(node):
                child_parts = []

                before_count = len(parts)
                visit(child)
                child_parts.extend(parts[before_count:])
                del parts[before_count:]

                if child_parts:
                    block_parts.extend(child_parts)

                if child.tail and child.tail.strip():
                    block_parts.append(child.tail.strip())

            text = _clean_text(" ".join(block_parts))

            if text:
                parts.append(text)

            return

        if node.text and node.text.strip():
            parts.append(node.text.strip())

        for child in list(node):
            visit(child)

            if child.tail and child.tail.strip():
                parts.append(child.tail.strip())

    visit(element)

    return "\n\n".join(
        part for part in parts if part
    )


def _extract_references(root):
    references = []

    for reference_list in _find_all(root, "ref-list"):
        for reference in list(reference_list):
            if _local_name(reference) != "ref":
                continue

            text = _element_text(reference)

            if text:
                references.append(text)

    return references


def _clean_text(text):
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n[ \t]+", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()
