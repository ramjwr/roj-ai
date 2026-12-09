
import json
from pathlib import Path


MAX_FILE_SIZE = 50 * 1024 * 1024
MAX_NOTEBOOK_CELLS = 10000
MAX_OUTPUT_CHARS = 1_000_000


def parse_notebook(file_path):
    """
    Extract Markdown, code, and textual outputs from Jupyter notebooks.
    Code is extracted as text and is never executed.
    """

    path = Path(file_path)

    if not path.exists() or not path.is_file():
        raise FileNotFoundError("Notebook file not found")

    if path.suffix.lower() != ".ipynb":
        raise ValueError("Unsupported notebook format")

    if path.stat().st_size > MAX_FILE_SIZE:
        raise ValueError("Notebook file exceeds the maximum allowed size")

    try:
        raw_content = path.read_text(encoding="utf-8-sig")
        notebook = json.loads(raw_content)
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError("Invalid Jupyter Notebook file") from exc

    if not isinstance(notebook, dict):
        raise ValueError("Invalid notebook structure")

    cells = notebook.get("cells")

    if not isinstance(cells, list):
        raise ValueError("Invalid notebook cells structure")

    if len(cells) > MAX_NOTEBOOK_CELLS:
        raise ValueError("Notebook contains too many cells")

    content_parts = []
    output_chars = 0

    for index, cell in enumerate(cells, start=1):
        if not isinstance(cell, dict):
            continue

        cell_type = cell.get("cell_type", "unknown")

        if not isinstance(cell_type, str):
            cell_type = "unknown"

        source = _as_text(cell.get("source", ""))

        content_parts.append(f"[Cell {index} - {cell_type}]")

        if source.strip():
            content_parts.append(source.strip())

        if cell_type != "code":
         continue

        # Stop collecting outputs after the limit,
        # but continue extracting subsequent notebook cells.
        if output_chars >= MAX_OUTPUT_CHARS:
         continue

        outputs = cell.get("outputs", [])
        if not isinstance(outputs, list):
            continue

        for output in outputs:
            if not isinstance(output, dict):
                continue

            output_text = _extract_output_text(output)

            if not output_text:
                continue

            remaining = MAX_OUTPUT_CHARS - output_chars

            if remaining <= 0:
                content_parts.append("[Output text limit reached]")
                break

            if len(output_text) > remaining:
                output_text = output_text[:remaining]
                content_parts.append("[Execution Output]")
                content_parts.append(output_text)
                content_parts.append("[Output text limit reached]")
                output_chars += len(output_text)
                break

            content_parts.append("[Execution Output]")
            content_parts.append(output_text)
            output_chars += len(output_text)

        

    return {
        "filename": path.name,
        "file_type": "ipynb",
        "total_pages": 1,
        "pages": [
            {
                "page_number": 1,
                "content": "\n\n".join(content_parts).strip(),
            }
        ],
    }


def _as_text(value):
    if isinstance(value, str):
        return value

    if isinstance(value, list):
        return "".join(
            item for item in value
            if isinstance(item, str)
        )

    return ""


def _extract_output_text(output):
    output_type = output.get("output_type")

    if output_type == "stream":
        return _as_text(output.get("text", "")).strip()

    if output_type in {"execute_result", "display_data"}:
        data = output.get("data", {})

        if not isinstance(data, dict):
            return ""

        text = _as_text(data.get("text/plain", ""))

        if not text:
            text = _as_text(data.get("text/html", ""))

        return text.strip()

    if output_type == "error":
        traceback = output.get("traceback", [])

        if isinstance(traceback, list):
            return "\n".join(
                line for line in traceback
                if isinstance(line, str)
            ).strip()

    return ""
