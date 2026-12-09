
import re
from pathlib import Path


SUPPORTED_ACADEMIC_EXTENSIONS = {
    ".tex",
    ".bib",
    ".ris",
    ".nbib",
}

MAX_FILE_SIZE = 50 * 1024 * 1024
MAX_OUTPUT_CHARS = 5_000_000


def parse_academic_file(file_path):
    """
    Extract readable text and bibliographic information from academic files.
    LaTeX commands are never executed or compiled.
    """
    path = Path(file_path)

    if not path.exists() or not path.is_file():
        raise FileNotFoundError("Academic file not found")

    extension = path.suffix.lower()

    if extension not in SUPPORTED_ACADEMIC_EXTENSIONS:
        raise ValueError("Unsupported academic file format")

    if path.stat().st_size > MAX_FILE_SIZE:
        raise ValueError("Academic file exceeds the maximum allowed size")

    content = _read_text(path)

    if extension == ".tex":
        extracted = _parse_latex(content)
    elif extension == ".bib":
        extracted = _parse_bibtex(content)
    elif extension == ".ris":
        extracted = _parse_ris(content)
    else:
        extracted = _parse_nbib(content)

    extracted = extracted[:MAX_OUTPUT_CHARS].strip()

    return {
        "filename": path.name,
        "file_type": extension.lstrip("."),
        "total_pages": 1,
        "pages": [
            {
                "page_number": 1,
                "content": extracted,
            }
        ],
    }


def _read_text(path):
    raw = path.read_bytes()

    try:
        from charset_normalizer import from_bytes

        detected = from_bytes(raw).best()

        if detected is not None:
            return str(detected)

    except Exception:
        pass

    return raw.decode("utf-8-sig", errors="replace")


def _parse_latex(content):
    """Extract readable text from LaTeX without compiling or executing it."""
    text = _remove_latex_comments(content)

    text = re.sub(
        r"\\begin\s*\{(verbatim\*?|lstlisting|minted)\}"
        r".*?"
        r"\\end\s*\{\1\}",
        " ",
        text,
        flags=re.DOTALL,
    )

    text = re.sub(
        r"\\begin\s*\{(?:equation\*?|align\*?|"
        r"gather\*?|multline\*?|math|displaymath)\}"
        r".*?"
        r"\\end\s*\{(?:equation\*?|align\*?|"
        r"gather\*?|multline\*?|math|displaymath)\}",
        " [Formula] ",
        text,
        flags=re.DOTALL,
    )

    text = re.sub(
        r"\\(?:part|chapter|section|subsection|"
        r"subsubsection|paragraph|subparagraph)"
        r"\*?\s*\{([^{}]*)\}",
        r"\n\n\1\n",
        text,
    )

    text = re.sub(
        r"\\(?:textbf|textit|emph|underline|texttt|"
        r"textrm|textsf|textsc|mbox|mathrm|mathbf)"
        r"\s*\{([^{}]*)\}",
        r"\1",
        text,
    )

    text = re.sub(
        r"\\href\s*\{([^{}]*)\}\s*\{([^{}]*)\}",
        r"\2 (\1)",
        text,
    )

    text = re.sub(
        r"\\url\s*\{([^{}]*)\}",
        r"\1",
        text,
    )

    text = re.sub(
        r"\\(?:cite|citep|citet|ref|pageref|"
        r"autoref|eqref|label)\*?\s*\{([^{}]*)\}",
        r"[\1]",
        text,
    )

    text = re.sub(
        r"\\(?:begin|end)\s*\{[^{}]*\}",
        "\n",
        text,
    )

    replacements = {
        r"\\&": "&",
        r"\\%": "%",
        r"\\_": "_",
        r"\\#": "#",
        r"\\$": "$",
        r"\\{": "{",
        r"\\}": "}",
    }

    for pattern, replacement in replacements.items():
        text = re.sub(
            pattern,
            lambda _: replacement,
            text,
        )

    text = re.sub(
        r"\$\$.*?\$\$",
        " [Formula] ",
        text,
        flags=re.DOTALL,
    )
    text = re.sub(
        r"\$[^$]*\$",
        " [Formula] ",
        text,
        flags=re.DOTALL,
    )
    text = re.sub(
        r"\\\[.*?\\\]",
        " [Formula] ",
        text,
        flags=re.DOTALL,
    )
    text = re.sub(
        r"\\\(.*?\\\)",
        " [Formula] ",
        text,
        flags=re.DOTALL,
    )

    text = re.sub(
        r"\\[a-zA-Z@]+\*?(?:\[[^\]]*\])?",
        " ",
        text,
    )

    text = text.replace("{", " ").replace("}", " ")

    return _clean_text(text)


def _remove_latex_comments(text):
    """Remove unescaped LaTeX comments."""
    result = []

    for line in text.splitlines():
        output = []
        index = 0

        while index < len(line):
            char = line[index]

            if char == "%":
                backslashes = 0
                position = index - 1

                while position >= 0 and line[position] == "\\":
                    backslashes += 1
                    position -= 1

                if backslashes % 2 == 0:
                    break

            output.append(char)
            index += 1

        result.append("".join(output))

    return "\n".join(result)


def _parse_bibtex(content):
    """
    Extract BibTeX entries using balanced delimiters.
    Handles nested braces, quoted values, and multiline fields.
    """
    entries = []
    index = 0
    length = len(content)

    while index < length:
        at_position = content.find("@", index)

        if at_position == -1:
            break

        index = at_position + 1

        type_match = re.match(
            r"\s*([a-zA-Z]+)\s*",
            content[index:],
        )

        if not type_match:
            continue

        entry_type = type_match.group(1).lower()
        index += type_match.end()

        if index >= length or content[index] not in "{(":
            continue

        opening = content[index]
        closing = "}" if opening == "{" else ")"

        if entry_type == "comment":
            end_position = content.find(closing, index + 1)

            if end_position == -1:
                break

            index = end_position + 1
            continue

        body, next_index = _read_bibtex_entry(
            content,
            index,
            opening,
            closing,
        )

        if body is None:
            break

        index = next_index

        if entry_type in {"preamble", "string"}:
            entries.append(
                f"Entry type: {entry_type}\n{_clean_text(body)}"
            )
            continue

        parts = _split_bibtex_fields(body)

        if not parts:
            continue

        citation_key = parts[0].strip()

        if not citation_key:
            continue

        entry_lines = [
            f"Entry type: {entry_type}",
            f"Citation key: {citation_key}",
        ]

        for field in parts[1:]:
            if "=" not in field:
                continue

            name, value = field.split("=", 1)
            name = name.strip()
            value = _clean_bibtex_value(value)

            if name:
                entry_lines.append(f"{name}: {value}")

        entries.append("\n".join(entry_lines))

    return "\n\n".join(entries) if entries else _clean_text(content)


def _read_bibtex_entry(content, start, opening, closing):
    """Read one BibTeX entry while respecting nested braces and quotes."""
    depth = 0
    in_quote = False
    escaped = False

    for index in range(start, len(content)):
        char = content[index]

        if escaped:
            escaped = False
            continue

        if char == "\\":
            escaped = True
            continue

        # Quoted values must be respected in both {...} and (...) entries.
        if char == '"':
            in_quote = not in_quote
            continue

        if in_quote:
            continue

        if char == opening:
            depth += 1
        elif char == closing:
            depth -= 1

            if depth == 0:
                return content[start + 1:index], index + 1

    return None, len(content)


def _split_bibtex_fields(body):
    """Split BibTeX fields at commas outside nested braces and quotes."""
    fields = []
    current = []
    depth = 0
    in_quote = False
    escaped = False

    for char in body:
        if escaped:
            current.append(char)
            escaped = False
            continue

        if char == "\\":
            current.append(char)
            escaped = True
            continue

        if char == '"' and depth == 0:
            in_quote = not in_quote

        elif not in_quote:
            if char == "{":
                depth += 1
            elif char == "}":
                depth = max(0, depth - 1)

            if char == "," and depth == 0:
                fields.append("".join(current).strip())
                current = []
                continue

        current.append(char)

    if current:
        fields.append("".join(current).strip())

    return fields


def _clean_bibtex_value(value):
    value = value.strip().rstrip(",")

    if len(value) >= 2:
        if (
            (value[0] == "{" and value[-1] == "}")
            or (value[0] == '"' and value[-1] == '"')
        ):
            value = value[1:-1]

    value = re.sub(r"\s+", " ", value)

    return value.strip()


def _parse_ris(content):
    """Extract RIS records using their two-character field tags."""
    records = []
    current_record = []

    for line in content.splitlines():
        match = re.match(
            r"^\s*([A-Z0-9]{2})\s*-\s*(.*)$",
            line,
        )

        if not match:
            if current_record and line.strip():
                current_record.append(line.strip())
            continue

        tag, value = match.groups()

        if tag == "TY" and current_record:
            records.append("\n".join(current_record))
            current_record = []

        if tag == "ER":
            if current_record:
                records.append("\n".join(current_record))
                current_record = []
            continue

        current_record.append(f"{tag}: {value.strip()}")

    if current_record:
        records.append("\n".join(current_record))

    return "\n\n".join(records) if records else _clean_text(content)


def _parse_nbib(content):
    """Extract PubMed/MEDLINE tagged records."""
    records = []
    current_record = []

    for line in content.splitlines():
        if not line.strip():
            if current_record:
                records.append("\n".join(current_record))
                current_record = []
            continue

        match = re.match(
            r"^([A-Z0-9]{2,4})\s*-\s*(.*)$",
            line,
        )

        if match:
            tag, value = match.groups()
            current_record.append(f"{tag}: {value.strip()}")

        elif current_record:
            current_record.append(line.strip())

    if current_record:
        records.append("\n".join(current_record))

    return "\n\n".join(records) if records else _clean_text(content)


def _clean_text(text):
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n[ \t]+", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()
