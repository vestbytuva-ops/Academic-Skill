"""Editable exhibits with fixed reading order. Shared citation and notes handling stays in the deck builder."""
from datetime import date
import re
from unicodedata import east_asian_width, combining

from forskningsdata import entries, record, text
import lesson_slides


def limited(node, key, where, units):
    value = text(node, key, where)
    width = sum(0 if combining(c) else 2 if east_asian_width(c) in ("W", "F") else 1 for c in value)
    if width > units or any(ord(c) < 32 for c in value):
        raise ValueError(f"{where}.{key}: shorten the label or move detail into notes")
    return value


def validate(layout, context):
    record(layout, context)
    kind = text(layout, "kind", context)
    for name in ("source", "location"):
        text(layout, name, context)
    common = {"kind", "source", "location"}
    if kind in ("choice", "search"):
        expected = common | lesson_slides.validate_layout(layout, context, limited)
    elif kind == "process":
        expected = common | {"stages"}
        stages = entries(layout, "stages", context)
        if not 2 <= len(stages) <= 4:
            raise ValueError(f"{context}: a process needs two to four stages")
        for number, item in enumerate(stages, 1):
            where = f"{context} stage {number}"
            if set(record(item, where)) != ({"value", "label", "to_next"} if number < len(stages)
                                             else {"value", "label"}):
                raise ValueError(f"{where}: supply a value, label and a relationship to the next stage only")
            limited(item, "value", where, 6 if len(stages) < 4 else 4)
            limited(item, "label", where, 40 if len(stages) < 4 else 25)
            if number < len(stages):
                text(item, "to_next", where)
    elif kind == "comparison":
        expected = common | {"headers", "rows", "alt", "align"}
        if "right_source" in layout or "right_location" in layout:
            for key in ("right_source", "right_location"):
                text(layout, key, context)
                expected.add(key)
        text(layout, "alt", context)
        if layout.get("align") not in ("numbers", "text"):
            raise ValueError(f"{context}: align the two sides as numbers or text")
        headers = entries(layout, "headers", context)
        rows = entries(layout, "rows", context)
        if not 1 <= len(rows) <= 4:
            raise ValueError(f"{context}: compare one to four dimensions")
        for index, row in enumerate([headers, *rows]):
            if not isinstance(row, list) or len(row) != 3:
                raise ValueError(f"{context}: use three cells per row")
            for column, cell in enumerate(row):
                limit = 20 if index == 0 else (30 if column == 0 else 42)
                limited({"cell": cell}, "cell", f"{context} row {index}", limit)
        for labels in (headers, [row[0] for row in rows]):
            if len({label.strip().casefold() for label in labels}) != len(labels):
                raise ValueError(f"{context}: distinguish the sides and the comparison dimensions")
    elif kind == "timeline":
        expected = common | {"events"}
        events = entries(layout, "events", context)
        if not 2 <= len(events) <= 4:
            raise ValueError(f"{context}: use two to four time points")
        dates = []
        for number, item in enumerate(events, 1):
            where = f"{context} event {number}"
            if set(record(item, where)) != {"when", "event"}:
                raise ValueError(f"{where}: include just when and event")
            stamp = limited(item, "when", where, 15)
            limited(item, "event", where, 86 if len(events) < 4 else 72)
            # Only interpret dates the author expressed unambiguously. Never silently sort them.
            if re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", stamp):
                dates.append(date.fromisoformat(stamp))
        if dates != sorted(dates):
            raise ValueError(f"{context}: ISO dates must be in chronological order")
    elif kind == "case":
        expected = common | {"situation", "alternatives"}
        limited(layout, "situation", context, 104)
        choices = entries(layout, "alternatives", context)
        if len(choices) != 2:
            raise ValueError(f"{context}: contrast two explanations with a test for each")
        names = set()
        for index, option in enumerate(choices):
            where = f"{context} alternative {index + 1}"
            if set(record(option, where)) != {"explanation", "test"}:
                raise ValueError(f"{where}: include an explanation and a way to test it")
            names.add(limited(option, "explanation", where, 29).casefold())
            limited(option, "test", where, 78)
        if len(names) != 2:
            raise ValueError(f"{context}: the two explanations must be distinct")
    else:
        raise ValueError(f"{context}: unknown layout kind")
    if set(layout) != expected or kind != layout["kind"]:
        raise ValueError(f"{context}: check the fields for the {kind} layout")


def draw_process(slide, spec, box, ink, accent, rtl):
    from pptx.enum.shapes import MSO_SHAPE
    from pptx.enum.text import PP_ALIGN
    from pptx.util import Inches

    stages = spec["stages"]
    gap = 0.95
    width = (11.8 - (len(stages) - 1) * gap) / len(stages)
    for index, item in enumerate(stages):
        number = index + 1
        slot = len(stages) - number if rtl else index
        x = 0.75 + slot * (width + gap)
        size = 56 if len(stages) == 4 else 66
        size = min(size, int(width * 72 * 0.96 / len(item["value"])))
        value = box(slide, f"Stage {number}", [item["value"]], x, 2.02, width, 1.33,
                    size, bold=True, color=accent)
        label = box(slide, f"Stage label {number}", [item["label"]], x, 3.55, width, 1.9, 20, color=ink)
        for shape in (value, label):
            shape.text_frame.paragraphs[0].alignment = PP_ALIGN.CENTER
        if "to_next" in item:
            left = x - gap + 0.15 if rtl else x + width + 0.15
            arrow = slide.shapes.add_shape(MSO_SHAPE.LEFT_ARROW if rtl else MSO_SHAPE.RIGHT_ARROW,
                                           Inches(left), Inches(2.50), Inches(gap - 0.30), Inches(0.32))
            arrow.name = f"Link {number}"
            arrow.fill.solid()
            arrow.fill.fore_color.rgb = ink
            arrow.line.fill.background()
            arrow._element.nvSpPr.cNvPr.set("descr", item["to_next"])


def draw_comparison(slide, spec, box, ink, accent, paper, rtl):
    from pptx.dml.color import RGBColor
    from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
    from pptx.util import Inches, Pt

    rows = [spec["headers"], *spec["rows"]]
    height = min(4.05, 1.23 * len(rows))
    shape = slide.shapes.add_table(len(rows), 3, Inches(0.75), Inches(1.69 + (4.05 - height) / 2),
                                   Inches(11.8), Inches(height))
    shape.name = "Evidence comparison"
    shape._element.nvGraphicFramePr.cNvPr.set("descr", spec["alt"])
    table = shape.table
    table.first_row = True
    table.first_col = True
    if rtl:
        table._tbl.tblPr.set("rtl", "1")
    for index, width in enumerate([3.3, 4.25, 4.25]):
        table.columns[index].width = Inches(width)
    for i, row in enumerate(rows):
        for j, value in enumerate(row):
            cell = table.cell(i, j)
            cell.text = value
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.margin_top = cell.margin_bottom = Pt(2)
            cell.fill.solid()
            cell.fill.fore_color.rgb = ink if i == 0 else (RGBColor.from_string("E0EDE9") if i % 2 else paper)
            paragraph = cell.text_frame.paragraphs[0]
            paragraph.alignment = PP_ALIGN.RIGHT if rtl or (j and spec["align"] == "numbers") else PP_ALIGN.LEFT
            if rtl:
                paragraph._p.get_or_add_pPr().set("rtl", "1")
            paragraph.space_after = Pt(0)
            paragraph.font.name = "Aptos"
            paragraph.font.size = Pt(17)
            paragraph.font.bold = not i or not j
            paragraph.font.color.rgb = paper if not i else ink


def draw_timeline(slide, spec, box, ink, accent, paper, rtl):
    from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
    from pptx.util import Pt

    events = spec["events"]
    step = 4.25 / len(events)
    # These are successive observations, with no distance scale implied by elapsed time.
    for index, event in enumerate(events):
        top = 1.61 + step * index
        label_x, text_x = (9.35, 0.75) if rtl else (0.75, 4.40)
        stamp = box(slide, f"When {index + 1}", [event["when"]], label_x, top,
                    3.20, step - 0.09, 23, color=accent, bold=True)
        detail = box(slide, f"Event {index + 1}", [event["event"]], text_x, top,
                     8.15, step - 0.09, 21, color=ink)
        stamp.text_frame.margin_left = stamp.text_frame.margin_right = Pt(6)
        stamp.text_frame.paragraphs[0].alignment = PP_ALIGN.LEFT if rtl else PP_ALIGN.RIGHT
        for item in (stamp, detail):
            item.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
            item.text_frame.paragraphs[0].space_after = 0


def draw_case(slide, spec, box, ink, accent, paper, rtl):
    from pptx.enum.text import MSO_ANCHOR

    lead, side = (7.5, 0.75) if rtl else (0.75, 6.60)
    brief = box(slide, "Situation", [spec["situation"]], lead, 1.69, 5.05, 4.0,
                29, bold=True, color=accent)
    brief.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    brief.text_frame.paragraphs[0].space_after = 0
    for index, option in enumerate(spec["alternatives"]):
        y = 1.67 + 2.20 * index
        box(slide, f"Explanation {index + 1}", [option["explanation"]], side, y, 5.95, 0.58,
            22, bold=True, color=ink)
        box(slide, f"Test {index + 1}", [option["test"]], side, y + 0.62, 5.95, 1.36,
            19, color=ink)


def draw(slide, layout, box, ink, accent, paper, rtl):
    if layout["kind"] == "choice":
        lesson_slides.draw_choice(slide, layout, box, ink, accent, paper, rtl)
    elif layout["kind"] == "search":
        lesson_slides.draw_search(slide, layout, box, ink, accent, paper, rtl)
    elif layout["kind"] == "process":
        draw_process(slide, layout, box, ink, accent, rtl)
    elif layout["kind"] == "comparison":
        draw_comparison(slide, layout, box, ink, accent, paper, rtl)
    elif layout["kind"] == "timeline":
        draw_timeline(slide, layout, box, ink, accent, paper, rtl)
    elif layout["kind"] == "case":
        draw_case(slide, layout, box, ink, accent, paper, rtl)
    else:
        raise ValueError("Unknown layout kind")
