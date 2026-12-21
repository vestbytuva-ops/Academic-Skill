"""Small local text tables for screening and evidence extraction."""

import csv
import io
import json
import unicodedata
from hashlib import sha256

DELIMITERS = {"semicolon": ";", "comma": ","}


def version(data):
    """Bind a row to the review context for change detection, not authentication."""
    canonical = json.dumps(data, sort_keys=True, ensure_ascii=True, allow_nan=False, separators=(",", ":"))
    return "v1-" + sha256(canonical.encode("utf-8")).hexdigest()[:24]


def plain_cell(value):
    """Keep free text from being interpreted as a formula on spreadsheet import."""
    if not isinstance(value, str):
        raise ValueError("Expected a text cell")
    if "\x00" in value:
        raise ValueError("Unexpected null character in table")
    value = value.replace("\r\n", "\n").replace("\r", "\n")
    probe = unicodedata.normalize("NFKC", value)
    first = next((c for c in probe if not (c.isspace() or unicodedata.category(c) == "Cf")), "")
    if first in ("=", "+", "-", "@") or value.startswith(("\t", "\n")):
        return "'" + value
    return value


def csv_bytes(columns, rows, delimiter="semicolon"):
    """One consistent header, UTF-8 BOM and quoted cells for spreadsheet readers."""
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer, delimiter=DELIMITERS[delimiter], quoting=csv.QUOTE_ALL)
    writer.writerow(columns)
    for row in rows:
        if set(row) != set(columns):
            raise ValueError("Row does not match the selected columns")
        writer.writerow(plain_cell(row[key]) for key in columns)
    return buffer.getvalue().encode("utf-8-sig")


def read_rows(path, columns):
    """Read comma or semicolon CSV with an exact, unique set of column names."""
    try:
        with path.open(encoding="utf-8-sig", newline="") as source:
            head = source.readline()
            for symbol in DELIMITERS.values():
                try:
                    header = next(csv.reader([head], delimiter=symbol, strict=True))
                except csv.Error:
                    continue
                if len(header) == len(columns) and set(header) == set(columns):
                    break
            else:
                raise ValueError("Expected one of each column: " + ", ".join(columns))
            reader = csv.reader(source, delimiter=symbol, strict=True)
            for number, row in enumerate(reader, 2):
                if not row:
                    continue
                if len(row) != len(columns) or any("\x00" in cell for cell in row):
                    raise ValueError(f"Invalid cells in record {number}")
                yield number, dict(zip(header, row, strict=True))
    except csv.Error:
        raise ValueError("Cannot parse the CSV. Check quoting and field lengths.") from None
