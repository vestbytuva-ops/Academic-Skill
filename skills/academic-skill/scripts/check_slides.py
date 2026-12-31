"""Check generated academic decks locally. Geometry cannot establish rendered fit or accessibility."""
import argparse
from itertools import combinations
import hashlib
import json
import math
from pathlib import Path
import sys
from zipfile import BadZipFile

from forskningsdata import entries, read_json, record, text

EMU = 12700  # DrawingML units per point
MIN_MARGIN = 12
TOLERANCE = 0.5


def rectangle(shape):
    return tuple(n / EMU for n in (shape.left, shape.top, shape.width, shape.height))


def intersects(first, second):
    a, b, w, h = first
    x, y, width, height = second
    return (min(a + w, x + width) - max(a, x) > TOLERANCE
            and min(b + h, y + height) - max(b, y) > TOLERANCE)


def allowance(data):
    """A reason applies to one pair of native shape IDs on one slide, never to the whole slide."""
    if set(record(data, "Intent")) != {"overlaps"}:
        raise ValueError("Supply only an overlaps list")
    approved = set()
    for item in entries(data, "overlaps", "Intent"):
        if set(record(item, "Overlap")) != {"slide", "shapes", "reason"}:
            raise ValueError("An intentional overlap needs a slide, two shape IDs and a reason")
        text(item, "reason", "Overlap")
        ids = entries(item, "shapes", "Overlap")
        if len(ids) != 2 or ids[0] == ids[1] or any(type(n) is not int or n < 1 for n in [item["slide"], *ids]):
            raise ValueError("Use a one-based slide and two different positive shape IDs")
        pair = (item["slide"], *sorted(ids))
        if pair in approved:
            raise ValueError("Duplicate overlap reason")
        approved.add(pair)
    return approved


def finding(page, problem, *ids):
    return {"slide": page, "problem": problem, "shapes": list(ids)}


def geometry(deck, intent):
    approved = allowance(intent)
    issues, intentional, count = [], [], 0
    width, height = deck.slide_width / EMU, deck.slide_height / EMU
    if not len(deck.slides):
        issues.append(finding(0, "empty_deck"))
    for page, slide in enumerate(deck.slides, 1):
        bounds = {}
        for shape in slide.shapes:
            count += 1
            key = shape.shape_id
            if key in bounds:
                issues.append(finding(page, "duplicate_shape_id", key))
                continue
            try:
                bounds[key] = rectangle(shape)
            except (TypeError, ValueError):
                issues.append(finding(page, "missing_geometry", key))
                continue
            x, y, w, h = bounds[key]
            clearance = min(x, y, width - x - w, height - y - h)
            if w <= 0 or h <= 0 or clearance < -TOLERANCE:
                issues.append(finding(page, "outside_slide", key))
            elif clearance < MIN_MARGIN - TOLERANCE:
                issues.append(finding(page, "narrow_margin", key))
            if shape.rotation or hasattr(shape, "shapes"):
                issues.append(finding(page, "inspect_rotation_or_group", key))
        for first, second in combinations(sorted(bounds), 2):
            if intersects(bounds[first], bounds[second]):
                pair = page, first, second
                if pair in approved:
                    approved.remove(pair)
                    intentional.append({"slide": page, "shapes": [first, second]})
                else:
                    issues.append(finding(page, "overlap", first, second))
    for page, first, second in sorted(approved):
        issues.append(finding(page, "unused_overlap_reason", first, second))
    return {"slides": len(deck.slides), "shapes": count, "intentional_overlaps": intentional, "issues": issues}


def order_checks(page, slide):
    """Check known roles in native shape order. A screen-reader trial remains separate."""
    from pptx.enum.shapes import MSO_SHAPE_TYPE

    shapes = list(slide.shapes)
    title = slide.shapes.title
    if title is None or not title.text.strip():
        yield finding(page, "missing_navigation_title")
    elif shapes[0].shape_id != title.shape_id:
        yield finding(page, "title_not_first", title.shape_id)
    evidence = False
    footer = False
    body = []
    for shape in shapes:
        name = shape.name
        if name in ("Exhibit source", "Citations"):
            if not shape.has_text_frame or not shape.text.strip():
                yield finding(page, "empty_source", shape.shape_id)
            footer = True
            continue
        if footer:
            yield finding(page, "content_after_source", shape.shape_id)
        if name == "Jump" or name.startswith("Choice "):
            try:
                target = shape.click_action.target_slide
            except (KeyError, ValueError, AttributeError):
                target = None
            if target is None or target.slide_id == slide.slide_id:
                yield finding(page, "invalid_lesson_link", shape.shape_id)
        if name != "Title" and name != "Jump":
            body.append(name)
        graphic = shape.has_chart or shape.has_table or shape.shape_type == MSO_SHAPE_TYPE.PICTURE
        if graphic or name.startswith(("Link ", "!!", "Stage ", "When ")) or name in ("Situation", "Excerpt", "Question"):
            evidence = True
        if graphic or name.startswith("Link "):
            properties = shape._element.find(".//{*}cNvPr")
            if properties is None or not properties.get("descr", "").strip():
                yield finding(page, "missing_alt", shape.shape_id)
        if shape.has_table and not shape.table.first_row:
            yield finding(page, "missing_header_row", shape.shape_id)
    if evidence and not footer:
        yield finding(page, "missing_source")
    expected = []
    if any(name.startswith(("Stage ", "Link ")) for name in body):
        stages = sum(name.startswith("Stage label ") for name in body)
        for i in range(1, stages + 1):
            expected += [f"Stage {i}", f"Stage label {i}"]
            if i < stages:
                expected.append(f"Link {i}")
    elif any(name.startswith(("When ", "Event ")) for name in body):
        for i in range(1, 1 + sum(name.startswith("When ") for name in body)):
            expected += [f"When {i}", f"Event {i}"]
    elif "Situation" in body:
        expected = ["Situation", "Explanation 1", "Test 1", "Explanation 2", "Test 2"]
    elif "Search interval" in body:
        expected = ["Search interval", "Search target", "!!Probe"]
        for i in range(sum(name.startswith("Value ") for name in body)):
            expected.extend((f"Value {i}", f"Index {i}"))
        expected += ["Search test", "Search update", "Reason"]
    elif "Question" in body:
        expected = ["Example"] if "Example" in body else []
        expected += ["Question", "Choice 1", "Choice 2"]
        if "Choice 3" in body:
            expected.append("Choice 3")
    elif any(name.startswith("!!") for name in body):
        expected = [next(name for name in body if name.startswith("!!")), "Measure"]
        if "Main points" in body:
            expected.append("Main points")
    if expected and body != expected:
        yield finding(page, "reading_order")


def luminance(color):
    """Relative luminance of an opaque sRGB triplet."""
    def linear(value):
        x = value / 255
        return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4
    return sum(weight * linear(channel) for weight, channel in zip((0.2126, 0.7152, 0.0722), bytes.fromhex(color)))


def ratio(first, second):
    low, high = sorted((luminance(first), luminance(second)))
    return (high + 0.05) / (low + 0.05)


def solid(node, inherited=None):
    if node is None:
        return inherited
    for fill in node:
        kind = fill.tag.split("}")[-1]
        if kind == "solidFill":
            color = fill.find("{*}srgbClr")
            if color is not None and not len(color) and len(color.get("val", "")) == 6:
                return color.get("val")
            return None
        if kind in ("gradFill", "blipFill", "pattFill", "grpFill"):
            return None
    return inherited


def contrast_checks(deck):
    """Evaluate declared colors of generated text. Do not guess a theme or picture background."""
    counts = {"tested_runs": 0, "unresolved_runs": 0, "linked_runs": 0}
    issues = []
    for page, slide in enumerate(deck.slides, 1):
        background = solid(slide._element.find(".//{*}bgPr"))
        for shape in slide.shapes:
            frames = []
            if shape.has_text_frame:
                frames.append((shape.text_frame, solid(shape._element.find("{*}spPr"), background)))
            elif shape.has_table:
                for cell in shape.table.iter_cells():
                    frames.append((cell.text_frame, solid(cell._tc.find("{*}tcPr"))))
            problems = set()
            for frame, bg in frames:
                for paragraph in frame.paragraphs:
                    defaults = paragraph._p.find("{*}pPr/{*}defRPr")
                    for run in paragraph.runs:
                        if not run.text.strip():
                            continue
                        props = run._r.find("{*}rPr")
                        if props is not None and props.find("{*}hlinkClick") is not None:
                            counts["linked_runs"] += 1
                            continue
                        color = solid(props, solid(defaults))
                        size = run.font.size or paragraph.font.size
                        bold = run.font.bold if run.font.bold is not None else paragraph.font.bold
                        if not color or not bg or not size:
                            counts["unresolved_runs"] += 1
                            problems.add("inspect_contrast")
                            continue
                        counts["tested_runs"] += 1
                        large = size.pt >= 18 or size.pt >= 14 and bold
                        if ratio(color, bg) < (3.0 if large else 4.5):
                            problems.add("low_text_contrast")
            for problem in sorted(problems):
                issues.append(finding(page, problem, shape.shape_id))
    return counts, issues


def audit(deck, intent=None):
    report = geometry(deck, {"overlaps": []} if intent is None else intent)
    for page, slide in enumerate(deck.slides, 1):
        report["issues"].extend(order_checks(page, slide))
    report["contrast"], problems = contrast_checks(deck)
    report["issues"].extend(problems)
    report["scope"] = "shape_geometry_native_roles_and_declared_text_contrast"
    report["rendered"] = False
    return report


def text_boxes(deck):
    """Return the expected area of every populated text box or unmerged comparison cell, in points."""
    for page, slide in enumerate(deck.slides, 1):
        for shape in slide.shapes:
            if shape.has_text_frame and shape.text.strip():
                yield (page, shape.shape_id, 0, 0), rectangle(shape)
            elif shape.has_table:
                table = shape.table
                top = shape.top
                rtl = table._tbl.tblPr.get("rtl") in ("1", "true")
                for r, row in enumerate(table.rows, 1):
                    edge = shape.left
                    for c, cell in enumerate(row.cells, 1):
                        width = table.columns[c - 1].width
                        left = shape.left + shape.width - (edge - shape.left) - width if rtl else edge
                        if cell.text.strip():
                            yield (page, shape.shape_id, r, c), (left / EMU, top / EMU, width / EMU, row.height / EMU)
                        edge += width
                    top += row.height


def include_measurements(report, deck, receipt, digest):
    """Compare native text bounds to the saved frames. Reject stale or incomplete measurements."""
    record(receipt, "Measurements")
    if (receipt.get("format") != "academic-powerpoint-bounds/1" or receipt.get("sha256") != digest
            or receipt.get("slides") != len(deck.slides)):
        raise ValueError("Measurements must refer to this exact presentation")
    expected = dict(text_boxes(deck))
    total = len(expected)
    cells = sum(1 for key in expected if key[2])
    for raw in entries(receipt, "readings", "Measurements"):
        row = record(raw, "Text position")
        key = tuple(row[name] for name in ("page", "shape", "row", "column"))
        if not all(type(n) is int for n in key) or key not in expected:
            raise ValueError("Unknown or duplicate text measurement")
        x, y, width, height = expected.pop(key)
        ink = entries(row, "ink", "Text position")
        if (len(ink) != 4 or any(type(n) not in (int, float) or not math.isfinite(n) for n in ink)
                or min(ink[2:]) <= 0):
            raise ValueError("Missing or invalid text bounds")
        left, top, w, h = ink
        if key[2]:
            # PowerPoint reports cell text relative to its anchor, unlike slide coordinates.
            # Compare dimensions only. In-cell alignment still needs a visual check.
            overflow = max(w - width, h - height)
        else:
            overflow = max(x - left, y - top, left + w - x - width, top + h - y - height)
        if overflow > 1.5:
            issue = finding(key[0], "text_overflow", key[1])
            if key[2]:
                issue["cell"] = list(key[2:])
            report["issues"].append({**issue, "points": round(overflow, 2)})
    if expected:
        raise ValueError("Incomplete text coverage")
    report["rendered"] = True
    report["scope"] += "_with_powerpoint_text_bounds"
    report["powerpoint"] = {"version": text(receipt, "version", "PowerPoint"),
                            "build": text(receipt, "build", "PowerPoint"), "readings": total,
                            "cell_dimensions_only": cells}


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("deck", type=Path, help="Generated .pptx file to check")
    parser.add_argument("--intent", type=Path, help="Local JSON with individually justified overlaps")
    parser.add_argument("--measurements", type=Path, help="Local bounds.json from the matching PowerPoint export")
    args = parser.parse_args()
    try:
        from pptx import Presentation
        from pptx.exc import PackageNotFoundError
    except ImportError:
        parser.error("Install python-pptx to check editable slides")
    try:
        if args.deck.suffix.lower() != ".pptx" or not args.deck.is_file():
            raise ValueError("Expected a local PPTX")
        with args.deck.open("rb") as source:
            digest = hashlib.sha256()
            if args.measurements:
                for chunk in iter(lambda: source.read(1 << 20), b""):
                    digest.update(chunk)
                source.seek(0)
            deck = Presentation(source)
            report = audit(deck, read_json(args.intent) if args.intent else None)
            if args.measurements:
                include_measurements(report, deck, read_json(args.measurements), digest.hexdigest())
    except (ValueError, OSError, TypeError, KeyError, AttributeError, BadZipFile, PackageNotFoundError) as exc:
        parser.error("Check the deck and optional review files. " + type(exc).__name__)
    print(json.dumps(report, ensure_ascii=True, allow_nan=False, indent=2))
    if report["issues"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
