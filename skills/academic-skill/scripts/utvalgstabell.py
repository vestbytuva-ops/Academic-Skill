"""Small local text tables for screening and evidence extraction."""

import csv
import io
import unicodedata

DELIMITERS = {"semicolon": ";", "comma": ","}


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
