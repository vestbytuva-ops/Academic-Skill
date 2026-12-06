"""Build an editable academic PowerPoint with notes, citations and native charts."""

import argparse
from collections import deque
from io import BytesIO
import json
from pathlib import Path
from textwrap import TextWrapper
from unicodedata import east_asian_width


POINT_SIZE = 22
POINT_LINE_HEIGHT = 29
POINT_GAP = 10
POINT_HEIGHT = 4.5
POINT_WIDTH = 11.8
CHART_POINT_HEIGHT = 3.9
CHART_POINT_WIDTH = 4.3


def point_lines(point, width):
    # Estimate wrapping with room for font substitution in the application that opens the deck.
    character_width = POINT_SIZE * 0.72
    if any(east_asian_width(character) in ("W", "F") for character in point):
        character_width = POINT_SIZE
    columns = int(width * 72 / character_width)
    wrapper = TextWrapper(width=columns, expand_tabs=False, replace_whitespace=False,
                          drop_whitespace=False, break_on_hyphens=False)
    lines = []
    for original in point.splitlines(keepends=True):
        line = original.rstrip("\r\n")
        wrapped = wrapper.wrap(line) or [line]
        wrapped[-1] += original[len(line):]
        lines.extend(wrapped)
    return lines


def point_pages(points, beside_chart):
    remaining = deque(points)
    while True:
        width = CHART_POINT_WIDTH if beside_chart else POINT_WIDTH
        box_height = CHART_POINT_HEIGHT if beside_chart else POINT_HEIGHT
        space = box_height * 72 - 12  # Leave room for text frame margins.
        page = []
        while remaining:
            lines = point_lines(remaining[0], width)
            height = len(lines) * POINT_LINE_HEIGHT + POINT_GAP
            if height <= space:
                page.append(remaining.popleft())
                space -= height
                continue
            if not page and not beside_chart:
                line_count = int((space - POINT_GAP) // POINT_LINE_HEIGHT)
                page.append("".join(lines[:line_count]))
                remaining[0] = "".join(lines[line_count:])
            break
        yield page
        if not remaining:
            return
        beside_chart = False


def mapping(value, field):
    if not isinstance(value, dict):
        raise ValueError(f"{field}: expected an object")
    return value


def text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field}: expected non-empty text")


def items(value, field):
    if not isinstance(value, list):
        raise ValueError(f"{field}: expected a list")
    return value


def citation_keys(slide):
    keys = list(slide.get("citations", []))
    if "chart" in slide:
        keys.append(slide["chart"].get("source"))
    return keys


def validate(plan):
    plan = mapping(plan, "Plan")
    text(plan.get("title"), "title")
    if "subtitle" in plan:
        text(plan["subtitle"], "subtitle")
    if plan.get("language", "nb") not in ("nb", "en"):
        raise ValueError("language must be nb or en")
    sources = mapping(plan.get("sources", {}), "sources")
    for key, value in sources.items():
        text(key, "source ID")
        source = mapping(value, key)
        for field in ("short", "reference"):
            text(source.get(field), f"{key}.{field}")

    slides = items(plan.get("slides"), "slides")
    if not slides:
        raise ValueError("slides must contain at least one content slide")
    for index, raw in enumerate(slides, 1):
        context = f"Slide {index}"
        slide = mapping(raw, context)
        text(slide.get("title"), f"{context}.title")
        for point in items(slide.get("points", []), f"{context}.points"):
            text(point, f"{context}.points")
        if "notes" in slide:
            text(slide["notes"], f"{context}.notes")
        if "seconds" in slide and (type(slide["seconds"]) is not int or slide["seconds"] <= 0):
            raise ValueError(f"{context}.seconds: expected a positive integer")
        items(slide.get("citations", []), f"{context}.citations")
        if "chart" in slide:
            chart = mapping(slide["chart"], f"{context}.chart")
            for field in ("category", "unit", "location"):
                text(chart.get(field), f"{context}.chart.{field}")
            values = items(chart.get("values"), f"{context}.chart.values")
            if not values:
                raise ValueError(f"{context}.chart.values needs at least one observation")
            for row in values:
                if not isinstance(row, list) or len(row) != 2:
                    raise ValueError(f"{context}.chart.values: expected [label, number]")
                text(row[0], f"{context}.chart.values")
                if type(row[1]) not in (int, float) or not -1e308 <= row[1] <= 1e308:
                    raise ValueError(f"{context}.chart.values: expected a finite number")
        for key in citation_keys(slide):
            if not isinstance(key, str) or key not in sources:
                raise ValueError(f"{context}: unknown source {key!r}")
    return plan


def build(plan):
    from pptx import Presentation
    from pptx.chart.data import CategoryChartData
    from pptx.dml.color import RGBColor
    from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION
    from pptx.util import Inches, Pt

    deck = Presentation()
    deck.slide_width, deck.slide_height = Inches(40 / 3), Inches(7.5)
    deck.core_properties.title = plan["title"]
    blank = deck.slide_layouts[6]
    ink, muted, accent = RGBColor.from_string("202B38"), RGBColor.from_string("495865"), RGBColor.from_string("17675E")
    english = plan.get("language") == "en"
    references = "References" if english else "Kilder"
    time_label = "Time" if english else "Tid"
    continued = "continued" if english else "forts."
    sources = plan.get("sources", {})

    def box(slide, name, lines, x, y, width, height, size, *, bold=False, color=ink, line_height=None):
        shape = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(width), Inches(height))
        shape.name = name
        frame = shape.text_frame
        frame.word_wrap = True
        frame.margin_left = frame.margin_right = 0
        for index, line in enumerate(lines):
            paragraph = frame.add_paragraph() if index else frame.paragraphs[0]
            paragraph.text = line
            paragraph.space_after = Pt(POINT_GAP)
            if line_height is not None:
                paragraph.line_spacing = Pt(line_height)
            paragraph.font.name = "Aptos"
            paragraph.font.size = Pt(size)
            paragraph.font.bold = bold
            paragraph.font.color.rgb = color
        return shape

    def add_points(slide, points, beside_chart=False):
        if points:
            x, width = (8.25, CHART_POINT_WIDTH) if beside_chart else (0.75, POINT_WIDTH)
            height = CHART_POINT_HEIGHT if beside_chart else POINT_HEIGHT
            box(slide, "Main points", points, x, 1.92, width, height, POINT_SIZE,
                line_height=POINT_LINE_HEIGHT)

    def add_citations(slide, keys):
        short_refs = [sources[key]["short"] for key in keys]
        if short_refs:
            box(slide, "Citations", [" · ".join(short_refs)], 0.75, 6.72, 11.8, 0.55, 13, color=muted)

    cover = deck.slides.add_slide(blank)
    box(cover, "Title", [plan["title"]], 0.75, 2.1, 11.8, 1.75, 42, bold=True)
    if "subtitle" in plan:
        box(cover, "Subtitle", [plan["subtitle"]], 0.75, 4.05, 11.8, 1.35, 22, color=muted)

    cited = {}
    for entry in plan["slides"]:
        slide = deck.slides.add_slide(blank)
        box(slide, "Title", [entry["title"]], 0.75, 0.45, 11.8, 1.2, 29, bold=True)
        has_chart = "chart" in entry
        pages = point_pages(entry.get("points", []), has_chart)
        points = next(pages)
        if has_chart:
            figure = entry["chart"]
            chart_data = CategoryChartData()
            chart_data.categories = [row[0] for row in figure["values"]]
            chart_data.add_series(figure["unit"], [row[1] for row in figure["values"]])
            chart_shape = slide.shapes.add_chart(
                XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(0.75), Inches(1.7),
                Inches(7.05 if points else 11.8), Inches(4.25), chart_data,
            )
            chart_shape.name = "Exhibit"
            chart = chart_shape.chart
            chart.has_title = False
            chart.has_legend = False
            for axis, caption in ((chart.category_axis, figure["category"]), (chart.value_axis, figure["unit"])):
                axis.has_title = True
                axis.axis_title.text_frame.text = caption
                axis.axis_title.text_frame.paragraphs[0].font.size = Pt(14)
                axis.tick_labels.font.size = Pt(15)
            chart.series[0].format.fill.solid()
            chart.series[0].format.fill.fore_color.rgb = accent
            chart.plots[0].has_data_labels = True
            labels = chart.plots[0].data_labels
            labels.position = XL_LABEL_POSITION.OUTSIDE_END
            labels.font.size = Pt(16)
            short = sources[figure["source"]]["short"]
            box(slide, "Exhibit source", [f'{short}, {figure["location"]}'], 0.75, 5.98, 11.8, 0.53, 13, color=muted)
        add_points(slide, points, has_chart)
        keys = list(dict.fromkeys(citation_keys(entry)))
        cited.update(dict.fromkeys(keys))
        add_citations(slide, (key for key in keys if key != entry.get("chart", {}).get("source")))
        notes = [entry["notes"]] if "notes" in entry else []
        if "seconds" in entry:
            notes.append(f'{time_label} {entry["seconds"]} s')
        if notes:
            slide.notes_slide.notes_text_frame.text = "\n".join(notes)
        for points in pages:
            continuation = deck.slides.add_slide(blank)
            title = f"{entry['title']} ({continued})"
            box(continuation, "Title", [title], 0.75, 0.45, 11.8, 1.2, 29, bold=True)
            add_points(continuation, points)
            add_citations(continuation, keys)

    refs = list(cited)
    for offset in range(0, len(refs), 3):
        slide = deck.slides.add_slide(blank)
        box(slide, "Title", [references], 0.75, 0.45, 11.8, 1.2, 29, bold=True)
        box(slide, "Bibliography", [sources[key]["reference"] for key in refs[offset:offset + 3]],
            0.75, 1.85, 11.8, 4.6, 18)
    return deck


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.output.suffix.lower() != ".pptx":
        parser.error("choose a new .pptx output file")
    try:
        plan = validate(json.loads(args.plan.read_text(encoding="utf-8-sig")))
        result = BytesIO()
        deck = build(plan)
        deck.save(result)
        with args.output.open("xb") as output:
            output.write(result.getbuffer())
    except ModuleNotFoundError as exc:
        parser.exit(1, f"Missing {exc.name}. See references/fagpresentasjon.md for installation.\n")
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    seconds = sum(slide.get("seconds", 0) for slide in plan["slides"])
    print(f"{len(deck.slides)} slides, {seconds} s of timed notes")


if __name__ == "__main__":
    main()
