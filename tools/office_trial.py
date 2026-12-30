"""Inspect the synthetic measurement task offline. This is not a general Office renderer."""
import hashlib
from io import BytesIO
from pathlib import Path
import posixpath
import re
from xml.etree import ElementTree as ET
from zipfile import BadZipFile, ZipFile

R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
LIMIT = 8 * 1024 * 1024
NAMES = ("measurements.xlsx", "measurements.docx")


def parts(path):
    if path.is_symlink() or not path.is_file() or path.stat().st_size > LIMIT:
        raise ValueError("Expected a small regular file")
    content = path.read_bytes()
    result = {}
    with ZipFile(BytesIO(content)) as package:
        names = package.namelist()
        if len(names) > 256 or len(set(names)) != len(names) or sum(p.file_size for p in package.infolist()) > 4 * LIMIT:
            raise ValueError("Ambiguous or oversized Office package")
        for name in names:
            if name.lower().endswith("vbaproject.bin"):
                raise ValueError("Macro projects are outside the trial")
            if not name.endswith((".xml", ".rels")):
                continue
            xml = package.read(name)
            if b"\x00" in xml or b"<!" in xml:
                raise ValueError("Expected simple UTF-8 Office XML")
            result[name] = ET.fromstring(xml)
    return result, hashlib.sha256(content).hexdigest()


def linked(xml, part, tag):
    directory, name = posixpath.split(part)
    rels = xml.get(posixpath.join(directory, "_rels", name + ".rels"), [])
    targets = {r.get("Id"): r.get("Target") for r in rels if r.get("TargetMode", "Internal") == "Internal"}
    for node in xml[part].iterfind(".//{*}" + tag):
        target = targets.get(node.get(R))
        if target:
            name = posixpath.normpath(posixpath.join(directory, target)).lstrip("/")
            if name in xml:
                yield node, name


def text_content(node):
    return "".join((t.text or "") for t in node.iterfind(".//{*}t")).strip()


def cell_value(cell, shared):
    kind = cell.get("t", "n")
    value = cell.findtext("{*}v")
    if kind == "inlineStr":
        return text_content(cell)
    if value is None:
        return None if kind == "n" and cell.find("{*}f") is None else ""
    if kind == "s":
        return shared[int(value)]
    return float(value) if kind == "n" else value


def worksheet(xml, node, path):
    shared = [text_content(item) for item in xml.get("xl/sharedStrings.xml", [])]
    cells = {c.get("r"): c for c in xml[path].iterfind(".//{*}sheetData/{*}row/{*}c")}
    data = {ref: cell_value(c, shared) for ref, c in cells.items()}
    # Recognise a direct average or one guarded against an empty range.
    # An unfamiliar layout needs human inspection instead of an inferred pass.
    for address, cell in cells.items():
        formula = (cell.findtext("{*}f") or "").upper().replace("$", "").replace(" ", "")
        guarded = re.fullmatch(r'IF\(COUNT\(([A-Z]+\d+:[A-Z]+\d+)\)(?:>0)?,AVERAGE\(\1\),""\)', formula)
        if guarded:
            formula = "AVERAGE(" + guarded.group(1) + ")"
        match = re.fullmatch(r"AVERAGE\(([A-Z]+)(\d+):\1(\d+)\)", formula)
        if not match:
            continue
        col, first, last = match.groups()
        if int(last) - int(first) != 3:
            continue
        series = [data.get(f"{col}{i}") for i in range(int(first), int(last) + 1)]
        expected = f"{col}{first}:{col}{last}"
        sheet = node.get("name")
        refs = {sheet + "!" + expected, "'" + sheet.replace("'", "''") + "'!" + expected}
        linked_chart = any(
            (f.text or "").replace("$", "") in refs
            for _, drawing in linked(xml, path, "drawing")
            for _, chart in linked(xml, drawing, "chart")
            for f in xml[chart].iterfind(".//{*}ser/{*}val/{*}numRef/{*}f")
        )
        count = any(
            (c.findtext("{*}f") or "").upper().replace("$", "").replace(" ", "") == f"COUNT({expected})"
            and data[ref] == 3 for ref, c in cells.items()
        )
        if series == [8, None, 13, 0]:
            return {"measurements": True, "average_cache": data[address] == 7,
                    "count_cache": count, "linked_chart": linked_chart}
    return None


def inspect(folder):
    folder = Path(folder)
    report = {}
    for filename in NAMES:
        try:
            xml, checksum = parts(folder / filename)
            if filename.endswith(".xlsx"):
                checks = next((result for sheet, path in linked(xml, "xl/workbook.xml", "sheet")
                               if sheet.get("state", "visible") == "visible"
                               and (result := worksheet(xml, sheet, path))), {"measurements": False})
            else:
                body = xml["word/document.xml"].find("{*}body")
                prose = " ".join(text_content(p) for p in body.iterfind(".//{*}p"))
                checks = {"editable_text": bool(prose),
                          "observed_summary_numbers": all(re.search(rf"(?<![\d.]){n}(?!\d)", prose)
                                                          for n in (7, 3))}
            report[filename] = {"sha256": checksum, "checks": checks}
        except (BadZipFile, OSError, ValueError, IndexError, KeyError, TypeError, AttributeError,
                NotImplementedError, RuntimeError, ET.ParseError):
            report[filename] = {"checks": {"readable": False}}
    return report
