"""Local source-region planning and visual checks for passages, diagrams and tables."""
from collections import defaultdict
import hashlib
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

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

def program(path, name):
    """Only run an explicitly selected, absolute tool. No lookup in the source folder."""
    if path is None:
        return None
    path = Path(path)
    if not path.is_absolute() or not path.is_file() or path.name.lower() not in (name, name + ".exe"):
        raise ValueError(f"Provide the absolute path to an installed {name}")
    return path


def read_image(path):
    from PIL import Image, ImageOps
    with Image.open(path, formats=["PNG", "JPEG", "TIFF"]) as image:
        if getattr(image, "n_frames", 1) != 1 or image.width * image.height > 24_000_000:
            raise ValueError("Use a single image up to 24 megapixels")
        # Honor the displayed orientation, without copying source metadata or embedded thumbnails.
        visible = ImageOps.exif_transpose(image)
        mode = "RGBA" if "A" in visible.getbands() or "transparency" in visible.info else "RGB"
        raster = visible.convert(mode)
        raster.info.clear()
        return raster


def render(source, page, renderer):
    if source.suffix.lower() != ".pdf":
        return read_image(source), None
    if not renderer:
        return None, "renderer_unavailable"
    with TemporaryDirectory() as scratch:
        prefix = Path(scratch) / "page"
        command = [str(renderer), "-png", "-singlefile", "-cropbox", "-scale-to", "2400",
                   "-f", str(page), "-l", str(page), str(source.resolve()), str(prefix)]
        try:
            result = subprocess.run(command, cwd=scratch, timeout=40, stdin=subprocess.DEVNULL,
                                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except (OSError, subprocess.TimeoutExpired):
            return None, "render_failed"
        if result.returncode or not prefix.with_suffix(".png").is_file():
            return None, "render_failed"
        return read_image(prefix.with_suffix(".png")), None


def extract_regions(source, plan, directory, *, renderer=None):
    """Save lossless crops of requested regions only. Physical pages remain one-based."""
    key, lang, pages = plan_regions(plan)
    renderer = program(renderer, "pdftoppm")
    flags = classify(source, pages)
    original = fingerprint(source)
    result = {"format": SCHEMA, "source": key, "language": lang, "source_sha256": original, "pages": []}
    sequence = 0
    for number, regions in pages.items():
        page = {"page": number, "text_layer_warnings": flags[number], "regions": []}
        result["pages"].append(page)
        try:
            image, warning = render(source, number, renderer)
        except ImportError:
            image, warning = None, "image_library_unavailable"
        if warning:
            page["text_layer_warnings"].append(warning)
        if image is not None:
            page["size"] = list(image.size)
        for data in regions:
            sequence += 1
            item = dict(data, checks=list(KINDS[data["kind"]]), method="manual", confidence=None)
            if image is not None:
                rect = pixels(item["box"], *image.size)
                target = directory / f"region-{sequence:03d}.png"
                with image.crop(rect) as crop, target.open("xb") as output:
                    crop.save(output, format="PNG")
                item.update(pixels=rect, crop=target.name, crop_sha256=fingerprint(target))
            page["regions"].append(item)
        if image is not None:
            image.close()
    if original != fingerprint(source):
        raise ValueError("Source changed during extraction")
    return result
