"""Local source-region planning and visual checks for passages, diagrams and tables."""
from collections import defaultdict
import hashlib
from pathlib import Path
import re

from forskningsdata import KEY, entries, record, text, unique_id
from kildetekst import text_layer_warnings

SCHEMA = "academic-scan/1"
MAX_INPUT = 64 * 1024 * 1024
MAX_REGIONS = 32
MAX_PAGES = 12
KINDS = {
    "passage": ("reading_order", "adjacent_columns", "punctuation"),
    "table": ("reading_order", "merged_cells", "row_and_column", "denominator", "units", "sign", "footnotes"),
    "figure": ("reading_order", "labels", "legend", "direction", "scale", "units", "footnotes"),
}


def bounds(box):
    if (not isinstance(box, list) or len(box) != 4 or any(type(x) is not int for x in box)
            or not 0 <= box[0] < box[2] <= 10000 or not 0 <= box[1] < box[3] <= 10000):
        raise ValueError("Box needs increasing left, top, right, bottom in ten-thousandths of the visible page")
    return list(box)


def pixels(box, width, height):
    left, top, right, bottom = bounds(box)
    return [left * width // 10000, top * height // 10000,
            (right * width + 9999) // 10000, (bottom * height + 9999) // 10000]


def plan_regions(plan):
    record(plan, "Scan plan")
    key = text(plan, "source", "Scan plan")
    lang = text(plan, "language", "Scan plan")
    if not KEY.fullmatch(key) or not re.fullmatch(r"[a-zA-Z]{2,8}(?:-[a-zA-Z0-9]{1,8})*", lang):
        raise ValueError("Expected a source ID and original language tag")
    regions = entries(plan, "regions", key)
    if set(plan) != {"source", "language", "regions"} or not 1 <= len(regions) <= MAX_REGIONS:
        raise ValueError("Supply only source, language and one to 32 regions")
    pages, seen = defaultdict(list), set()
    for region in regions:
        item = record(region, "Region")
        name = unique_id(item, seen, "Region")
        seen.add(name)
        if item.keys() - {"id", "page", "printed", "label", "kind", "box"}:
            raise ValueError("No paths, commands or pre-approved readings in a scan plan")
        page = item.get("page")
        if type(page) is not int or page < 1 or item.get("kind") not in KINDS:
            raise ValueError("Supply a physical page number and passage, table or figure")
        printed = text(item, "printed", name) if item.get("printed") is not None else None
        label = text(item, "label", name)
        pages[page].append({"id": name, "page": page, "printed": printed, "label": label,
                            "kind": item["kind"], "box": bounds(item.get("box"))})
    if len(pages) > MAX_PAGES:
        raise ValueError("Process at most twelve explicitly selected pages together")
    return key, lang, dict(sorted(pages.items()))


def fingerprint(source):
    digest = hashlib.sha256()
    with source.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def classify(source, pages):
    """Check only the explicitly selected physical pages. Never store their native text here."""
    if not source.is_file() or not 0 < source.stat().st_size <= MAX_INPUT:
        raise ValueError("Provide a local file up to 64 MiB")
    if source.suffix.lower() in {".png", ".jpg", ".jpeg", ".tif", ".tiff"}:
        if list(pages) != [1]:
            raise ValueError("A single image has one physical page")
        return {1: ["image_source"]}
    if source.suffix.lower() != ".pdf":
        raise ValueError("Choose a PDF or a single PNG, JPEG or TIFF image")
    try:
        from pypdf import PdfReader
        from pypdf.errors import PyPdfError
    except ImportError:
        return {i: ["pdf_reader_unavailable"] for i in pages}
    with source.open("rb") as stream:
        try:
            reader = PdfReader(stream)
            if reader.is_encrypted:
                raise ValueError("Use an authorized, unencrypted copy")
            if max(pages) > len(reader.pages):
                raise ValueError("Physical page is outside the PDF")
            flags = {}
            for n in pages:
                try:
                    flags[n] = text_layer_warnings(reader.pages[n - 1].extract_text() or "")
                except (PyPdfError, ValueError, KeyError, IndexError, TypeError):
                    flags[n] = ["extraction_failed"]
            return flags
        except (PyPdfError, KeyError, IndexError, TypeError):
            raise ValueError("Unreadable PDF structure") from None
