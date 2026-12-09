
from pathlib import Path
import tomllib

import yaml


SUPPORTED_CONFIG_EXTENSIONS = {
    ".yaml",
    ".yml",
    ".toml",
}

MAX_FILE_SIZE = 50 * 1024 * 1024
MAX_NESTING_DEPTH = 100
MAX_NODES = 200000


def parse_config_data(file_path):
    """
    Extract readable structured content from YAML and TOML files.
    """
    path = Path(file_path)

    if not path.exists() or not path.is_file():
        raise FileNotFoundError("Configuration file not found")

    extension = path.suffix.lower()

    if extension not in SUPPORTED_CONFIG_EXTENSIONS:
        raise ValueError("Unsupported configuration format")

    if path.stat().st_size == 0:
        raise ValueError("Configuration file is empty")

    if path.stat().st_size > MAX_FILE_SIZE:
        raise ValueError("Configuration file exceeds the size limit")

    try:
        raw_content = path.read_text(
            encoding="utf-8-sig",
            errors="strict",
        )

        if extension in {".yaml", ".yml"}:
            data = yaml.safe_load(raw_content)
        else:
            data = tomllib.loads(raw_content)

        lines = []
        _format_value(data, lines)

        return {
            "filename": path.name,
            "file_type": extension.lstrip("."),
            "total_pages": 1,
            "pages": [
                {
                    "page_number": 1,
                    "content": "\n".join(lines).strip(),
                }
            ],
        }

    except (OSError, UnicodeError, ValueError, yaml.YAMLError,
            RecursionError, tomllib.TOMLDecodeError) as exc:
        raise RuntimeError(
            f"Unable to parse configuration file '{path.name}': {exc}"
        ) from exc
    except Exception as exc:
        raise RuntimeError(
            f"Unexpected error parsing configuration file "
            f"'{path.name}': {exc}"
        ) from exc


def _format_value(value, lines, path="root"):
    """
    Convert nested configuration data into readable text.

    Protects against excessive nesting, excessive node counts,
    and circular references.
    """
    state = {
        "node_count": 0,
        "active_containers": set(),
    }

    _walk_value(
        value=value,
        lines=lines,
        path=path,
        depth=0,
        state=state,
    )


def _walk_value(value, lines, path, depth, state):
    state["node_count"] += 1

    if state["node_count"] > MAX_NODES:
        raise ValueError("Configuration contains too many elements")

    if depth > MAX_NESTING_DEPTH:
        raise ValueError("Configuration nesting depth exceeds the limit")

    if isinstance(value, dict):
        if not value:
            lines.append(f"{path}: {{}}")
            return

        _enter_container(value, state)

        try:
            for key, child in value.items():
                child_path = f"{path}.{key}"

                if isinstance(child, (dict, list)):
                    lines.append(f"{child_path}:")
                    _walk_value(
                        child,
                        lines,
                        child_path,
                        depth + 1,
                        state,
                    )
                else:
                    lines.append(
                        f"{child_path}: {_format_scalar(child)}"
                    )
        finally:
            state["active_containers"].remove(id(value))

    elif isinstance(value, list):
        if not value:
            lines.append(f"{path}: []")
            return

        _enter_container(value, state)

        try:
            for index, child in enumerate(value):
                child_path = f"{path}[{index}]"

                if isinstance(child, (dict, list)):
                    lines.append(f"{child_path}:")
                    _walk_value(
                        child,
                        lines,
                        child_path,
                        depth + 1,
                        state,
                    )
                else:
                    lines.append(
                        f"{child_path}: {_format_scalar(child)}"
                    )
        finally:
            state["active_containers"].remove(id(value))

    else:
        lines.append(f"{path}: {_format_scalar(value)}")


def _enter_container(value, state):
    """
    Detect circular references in YAML aliases.
    """
    object_id = id(value)

    if object_id in state["active_containers"]:
        raise ValueError(
            "Circular references are not supported in configuration data"
        )

    state["active_containers"].add(object_id)


def _format_scalar(value):
    """
    Format scalar values without losing their basic meaning.
    """
    if value is None:
        return "null"

    if isinstance(value, bool):
        return "true" if value else "false"

    if isinstance(value, str):
        return value

    return str(value)
