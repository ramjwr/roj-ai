
import json
import re
from pathlib import Path
import xml.etree.ElementTree as ET


SUPPORTED_STRUCTURED_EXTENSIONS = {".json", ".xml"}

MAX_FILE_SIZE = 50 * 1024 * 1024
MAX_JSON_DEPTH = 100
MAX_JSON_NODES = 200000
MAX_XML_DEPTH = 100
MAX_XML_ELEMENTS = 200000

XML_UNSAFE_DECLARATIONS = re.compile(
    r"<!\s*(DOCTYPE|ENTITY)\b",
    re.IGNORECASE,
)


def parse_structured_data(file_path):
    """
    Extract readable content from JSON and XML files.
    """
    path = Path(file_path)

    if not path.exists() or not path.is_file():
        raise FileNotFoundError("File not found")

    extension = path.suffix.lower()

    if extension not in SUPPORTED_STRUCTURED_EXTENSIONS:
        raise ValueError("Unsupported structured data format")

    if path.stat().st_size == 0:
        raise ValueError("Structured data file is empty")

    if path.stat().st_size > MAX_FILE_SIZE:
        raise ValueError("Structured data file exceeds the size limit")

    try:
        raw_content = path.read_text(
            encoding="utf-8-sig",
            errors="strict",
        )

        if extension == ".json":
            content = _parse_json(raw_content)
        else:
            content = _parse_xml(raw_content)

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

    except (OSError, UnicodeError, ValueError, RecursionError) as exc:
        raise RuntimeError(
            f"Unable to parse structured file '{path.name}': {exc}"
        ) from exc
    except Exception as exc:
        raise RuntimeError(
            f"Unexpected error parsing '{path.name}': {exc}"
        ) from exc


def _parse_json(raw_content):
    """
    Convert JSON objects and arrays into readable text.
    """
    data = json.loads(raw_content)
    lines = []
    node_count = 0

    def walk(value, current_path="root", depth=0):
        nonlocal node_count

        node_count += 1

        if node_count > MAX_JSON_NODES:
            raise ValueError("JSON contains too many elements")

        if depth > MAX_JSON_DEPTH:
            raise ValueError("JSON nesting depth exceeds the limit")

        if isinstance(value, dict):
            if not value:
                lines.append(f"{current_path}: {{}}")
                return

            for key, child in value.items():
                child_path = f"{current_path}.{key}"

                if isinstance(child, (dict, list)):
                    lines.append(f"{child_path}:")
                    walk(child, child_path, depth + 1)
                else:
                    lines.append(
                        f"{child_path}: {_format_json_value(child)}"
                    )

        elif isinstance(value, list):
            if not value:
                lines.append(f"{current_path}: []")
                return

            for index, child in enumerate(value):
                child_path = f"{current_path}[{index}]"

                if isinstance(child, (dict, list)):
                    lines.append(f"{child_path}:")
                    walk(child, child_path, depth + 1)
                else:
                    lines.append(
                        f"{child_path}: {_format_json_value(child)}"
                    )

        else:
            lines.append(
                f"{current_path}: {_format_json_value(value)}"
            )

    walk(data)

    return "\n".join(lines)


def _format_json_value(value):
    """
    Format JSON scalar values without losing their meaning.
    """
    if value is None:
        return "null"

    if isinstance(value, bool):
        return "true" if value else "false"

    if isinstance(value, str):
        return value

    return str(value)


def _parse_xml(raw_content):
    """
    Extract readable XML content with basic DTD/entity protection.
    """
    if XML_UNSAFE_DECLARATIONS.search(raw_content):
        raise ValueError(
            "XML documents containing DTD or ENTITY declarations "
            "are not supported for security reasons"
        )

    root = ET.fromstring(raw_content)

    lines = []
    element_count = 0

    def walk(element, depth=0):
        nonlocal element_count

        element_count += 1

        if element_count > MAX_XML_ELEMENTS:
            raise ValueError("XML contains too many elements")

        if depth > MAX_XML_DEPTH:
            raise ValueError("XML nesting depth exceeds the limit")

        indent = "  " * depth
        tag = _local_name(element.tag)

        attributes = " ".join(
            f'{_local_name(key)}="{value}"'
            for key, value in element.attrib.items()
        )

        heading = f"{indent}{tag}"

        if attributes:
            heading += f" [{attributes}]"

        lines.append(heading)

        text = (element.text or "").strip()

        if text:
            lines.append(f"{indent}  {text}")

        for child in element:
            walk(child, depth + 1)

            # Preserve text appearing after a child element.
            tail = (child.tail or "").strip()

            if tail:
                lines.append(f"{indent}  {tail}")

    walk(root)

    return "\n".join(lines)


def _local_name(tag):
    """
    Remove XML namespace information from an element or attribute name.
    """
    if not isinstance(tag, str):
        return str(tag)

    if "}" in tag:
        return tag.rsplit("}", 1)[-1]

    return tag
