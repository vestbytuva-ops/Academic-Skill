"""Read local research data without silently discarding duplicate fields."""

import json
import os
import re
from pathlib import Path
from tempfile import TemporaryDirectory


def distinct_fields(pairs):
    fields = {}
    for key, value in pairs:
        if key in fields:
            raise ValueError(f"Duplicate JSON field {key!r}")
        fields[key] = value
    return fields


def invalid_constant(value):
    raise ValueError(f"Invalid JSON number {value}")


def read_json(path, *, parse_float=float):
    with path.open(encoding="utf-8-sig") as handle:
        return json.load(handle, object_pairs_hook=distinct_fields, parse_constant=invalid_constant,
                         parse_float=parse_float)


def write_new(path, content, suffix):
    """Publish a complete local export without replacing files, even on a race."""
    if path.suffix.lower() != suffix or os.path.lexists(path):
        raise ValueError(f"Choose a new {suffix} file")
    with TemporaryDirectory(dir=path.parent) as folder:
        staged = Path(folder) / "output"
        staged.write_bytes(content)
        if os.name == "nt":
            os.rename(staged, path)
        else:
            os.link(staged, path)


KEY = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]*")


def record(value, context):
    if not isinstance(value, dict):
        raise ValueError(f"{context}: expected a JSON object")
    return value


def entries(entry, field, context):
    values = entry.get(field, [])
    if not isinstance(values, list):
        raise ValueError(f"{context}: {field} must be a list")
    return values


def text(entry, field, context):
    value = entry.get(field)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{context}: {field} must be non-empty text")
    return value.strip()


def unique_id(entry, seen, context):
    value = text(entry, "id", context)
    if not KEY.fullmatch(value) or value in seen:
        raise ValueError(f"{context}: invalid or duplicate ID {value!r}")
    return value
