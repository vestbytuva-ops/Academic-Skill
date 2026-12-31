"""Build an editable academic PowerPoint with notes, citations and native charts."""

import argparse
from collections import deque
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
import re
from textwrap import TextWrapper
from unicodedata import east_asian_width
from urllib.parse import urlsplit

from animate_powerpoint import TRANSITIONS, Transition, write_plan
from figure_labels import Labels, labels_for
from forskningsdata import KEY, read_json
from rens_kildelenker import clean_url
import lesson_slides
import slide_layouts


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
    for kind in ("chart", "focus", "quote", "layout"):
        if kind in slide:
            keys.append(slide[kind].get("source"))
            if kind == "layout" and "right_source" in slide[kind]:
                keys.append(slide[kind]["right_source"])
    return keys


def source_url(value):
    text(value, "Source URL")
    url = urlsplit(value)
    if (url.scheme not in ("http", "https") or not url.hostname or url.username is not None
            or url.port == 0 or "\\" in value or any(c.isspace() or ord(c) < 32 for c in value)):
        raise ValueError("Use a direct HTTP(S) source URL without credentials")
    return clean_url(value)


def validate_exhibit(slide, context):
    if len(slide.keys() & {"chart", "focus", "quote", "layout"}) > 1:
        raise ValueError(f"{context}: use one exhibit per slide")
    if "layout" in slide:
        if slide.get("points"):
            raise ValueError(f"{context}: move commentary on a structured layout to the notes")
        slide_layouts.validate(slide["layout"], context)
    if "focus" in slide:
        focus = mapping(slide["focus"], f"{context}.focus")
        for name in ("id", "value", "label", "location"):
            text(focus.get(name), f"{context}.focus.{name}")
        if not KEY.fullmatch(focus["id"]):
            raise ValueError(f"{context}: use a short ID for the focus object")
        if len(focus["value"]) > 7 or focus["value"].splitlines() != [focus["value"]] or "\t" in focus["value"]:
            raise ValueError(f"{context}: use a single short value of up to seven characters")
        if len(point_lines(focus["label"], 4.9)) > 3:
            raise ValueError(f"{context}: shorten the focus label")
        if sum(len(point_lines(item, 6.15)) + 1 for item in slide.get("points", [])) > 9:
            raise ValueError(f"{context}: move excess detail to notes or a new slide")
    if "quote" in slide:
        excerpt = mapping(slide["quote"], f"{context}.quote")
        for name in ("text", "location"):
            text(excerpt.get(name), f"{context}.quote.{name}")
        if "emphasis" in excerpt:
            part = excerpt["emphasis"]
            text(part, f"{context}.quote.emphasis")
            if (len(excerpt["text"].splitlines()) != 1 or excerpt["text"].find(part) == -1
                    or excerpt["text"].find(part) != excerpt["text"].rfind(part)):
                raise ValueError(f"{context}: highlight a single exact match in a one-line quotation")
        if "prompt" in excerpt:
            text(excerpt["prompt"], f"{context}.quote.prompt")
            if len(point_lines(excerpt["prompt"], 11.55)) > 2:
                raise ValueError(f"{context}: shorten the question below the quote")
        if len(point_lines(excerpt["text"], 7.0)) > (3 if "prompt" in excerpt else 4) or slide.get("points"):
            raise ValueError(f"{context}: use a short excerpt and keep commentary in notes")


def deck_labels(plan):
    """Accept a compact translation for languages outside the built-in menu."""
    language = plan.get("language", "nb")
    if "labels" not in plan:
        return labels_for(language)
    if not isinstance(language, str) or not re.fullmatch(r"[a-zA-Z]{2,8}(?:-[a-zA-Z0-9]{1,8})*", language):
        raise ValueError("Set a language tag for the supplied labels")
    names = ("references", "duration", "continued", "source", "sources")
    labels = mapping(plan["labels"], "labels")
    if set(labels) != set(names):
        raise ValueError("Supply exactly these labels: " + ", ".join(names))
    for name in names:
        text(labels[name], name)
    return Labels(labels["references"], labels["duration"], labels["continued"], "", "", ".",
                  labels["source"], labels["sources"])


def validate(plan):
    plan = mapping(plan, "Plan")
    text(plan.get("title"), "title")
    for field in ("subtitle", "opening_notes"):
        if field in plan:
            text(plan[field], field)
    deck_labels(plan)
    if plan.get("direction", "ltr") not in ("ltr", "rtl"):
        raise ValueError("Use ltr or rtl for the paragraph direction")
    if plan.get("theme", "classic") not in ("classic", "editorial", "studio", "journal"):
        raise ValueError("Choose classic, editorial, studio or journal")
    for name, limit in (("cover_mark", 3), ("series", 44)):
        if name in plan:
            if plan.get("theme") not in ("studio", "journal"):
                raise ValueError(f"Choose studio or journal to use {name}")
            slide_layouts.limited(plan, name, "Cover", limit)
    sources = mapping(plan.get("sources", {}), "sources")
    for key, value in sources.items():
        text(key, "source ID")
        source = mapping(value, key)
        if "url" in value:
            source_url(value["url"])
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
        validate_exhibit(slide, context)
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
            if "alt" in chart:
                text(chart["alt"], f"{context}.chart.alt")
            if "emphasis" in chart:
                text(chart["emphasis"], f"{context}.chart.emphasis")
                if sum(row[0] == chart["emphasis"] for row in values) != 1:
                    raise ValueError(f"{context}: chart emphasis must match one category")
            if "scale" in chart:
                scale = items(chart["scale"], f"{context}.chart.scale")
                if (len(scale) != 2 or any(type(n) not in (float, int) or not -1e308 <= n <= 1e308 for n in scale)
                        or not scale[0] <= 0 <= scale[1] or scale[0] >= scale[1]
                        or not all(scale[0] <= value <= scale[1] for _, value in values)):
                    raise ValueError(f"{context}: chart scale must include zero and all observations")
        for key in citation_keys(slide):
            if not isinstance(key, str) or key not in sources:
                raise ValueError(f"{context}: unknown source {key!r}")
    lesson_slides.validate_paths(plan, slide_layouts.limited)
    return plan


def set_new_deck_properties(deck):
    """Replace sample metadata only on new decks created from the bundled blank template."""
    from pptx.opc.constants import RELATIONSHIP_TYPE as RT

    properties = deck.core_properties
    properties.author = ""
    properties.last_modified_by = ""
    properties.created = properties.modified = datetime.now(timezone.utc)

    package = deck.part.package
    # The default preview is an empty white 4:3 rectangle, unrelated to the new slides.
    for rel in tuple(package.iter_rels()):
        if rel.reltype == RT.THUMBNAIL and rel.target_ref == "docProps/thumbnail.jpeg":
            package.drop_rel(rel.rId)

    try:
        app = package.part_related_by(RT.EXTENDED_PROPERTIES)
    except KeyError:
        return
    # The optional template record describes an empty 4:3 deck and an unrelated Office client.
    notes = sum(slide.has_notes_slide for slide in deck.slides)
    app.blob = (
        '<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties">'
        '<Application>python-pptx</Application><PresentationFormat>Widescreen</PresentationFormat>'
        f'<Slides>{len(deck.slides)}</Slides><Notes>{notes}</Notes></Properties>'
    ).encode("utf-8")


def chart_data_with_source(figure, citation):
    """Match the native chart ranges while writing every supplied label as literal text."""
    from pptx.chart.data import CategoryChartData
    from xlsxwriter import Workbook

    class CitedChartData(CategoryChartData):
        @property
        def xlsx_blob(self):
            payload = BytesIO()
            with Workbook(payload, {"in_memory": True, "strings_to_formulas": False,
                                    "strings_to_urls": False}) as book:
                sheet = book.add_worksheet("Sheet1")
                plain = book.add_format({"font_name": "Aptos", "font_size": 12})
                header = book.add_format({"font_name": "Aptos", "font_size": 12, "bold": True,
                                          "font_color": "#FFFFFF", "bg_color": "#17675E"})
                sheet.set_column(0, 0, 45)
                sheet.set_column(1, 1, 35)
                sheet.freeze_panes(1, 0)
                for column, name in enumerate(("category", "unit")):
                    sheet.write_string(0, column, figure[name], header)
                for row, (label, value) in enumerate(figure["values"], 1):
                    sheet.write_string(row, 0, label, plain)
                    sheet.write_number(row, 1, value, plain)
                sheet.write_string(len(figure["values"]) + 2, 0, citation, plain)
            return payload.getvalue()

    if (len(figure["values"]) > 1048573
            or any(len(value) > 32767 for value in [figure["unit"], figure["category"], citation,
                                                      *(row[0] for row in figure["values"])])):
        raise ValueError("Chart data exceeds the limits of an embedded worksheet")
    data = CitedChartData()
    data.categories = [row[0] for row in figure["values"]]
    data.add_series(figure["unit"], [row[1] for row in figure["values"]])
    return data


def compose(plan):
    from pptx import Presentation
    from pptx.dml.color import RGBColor
    from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION
    from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
    from pptx.util import Inches, Pt

    deck = Presentation()
    deck.slide_width, deck.slide_height = Inches(40 / 3), Inches(7.5)
    deck.core_properties.title = " ".join(plan["title"].splitlines())
    language = plan.get("language", "nb")
    wording = deck_labels(plan)
    deck.core_properties.language = language
    titled = deck.slide_layouts[5]
    ink, muted, accent = RGBColor.from_string("202B38"), RGBColor.from_string("495865"), RGBColor.from_string("17675E")
    theme = plan.get("theme", "classic")
    editorial = theme != "classic"
    if editorial:
        ink, muted, accent = map(RGBColor.from_string, ("112E3D", "465D67", "006657"))
    paper, highlight = map(RGBColor.from_string, ("FCFAF4", "B3EBDD"))
    if theme == "studio":
        ink, muted, accent, paper, highlight = map(
            RGBColor.from_string, ("101831", "425372", "304ACB", "F7F8FF", "DEFF65"))
    elif theme == "journal":
        ink, muted, accent, paper, highlight = map(
            RGBColor.from_string, ("351C21", "694D4F", "9F3020", "FFFAEE", "FFD28D"))
    sources = plan.get("sources", {})

    def new_slide(*, dark=False):
        slide = deck.slides.add_slide(titled)
        fill = slide.background.fill
        fill.solid()
        fill.fore_color.rgb = (ink if dark else paper) if editorial else RGBColor.from_string("FFFFFF")
        return slide

    def box(slide, name, lines, x, y, width, height, size, *, bold=False, color=ink, line_height=None):
        if name == "Title":
            # A named text box alone does not give a slide a native navigation title.
            shape = slide.shapes.title
            shape.left, shape.top, shape.width, shape.height = map(Inches, (x, y, width, height))
        else:
            shape = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(width), Inches(height))
        shape.name = name
        frame = shape.text_frame
        frame.word_wrap = True
        frame.auto_size = MSO_AUTO_SIZE.NONE
        frame.vertical_anchor = MSO_ANCHOR.TOP
        frame.margin_left = frame.margin_right = 0
        if name == "Main points":
            # Reserve a small end inset for font overhang and line wrapping in the desktop client.
            if plan.get("direction") == "rtl":
                frame.margin_left = Pt(8)
            else:
                frame.margin_right = Pt(8)
        for index, line in enumerate(lines):
            paragraph = frame.add_paragraph() if index else frame.paragraphs[0]
            paragraph.text = line
            paragraph.alignment = PP_ALIGN.LEFT
            paragraph.space_after = Pt(POINT_GAP)
            if line_height is not None:
                paragraph.line_spacing = Pt(line_height)
            paragraph.font.name = "Aptos"
            if theme == "journal" and name in ("Title", "Excerpt", "Question", "Cover mark"):
                paragraph.font.name = "Georgia"
            elif theme == "studio" and name in ("Title", "Cover mark", "Question"):
                paragraph.font.name = "Aptos Display"
            paragraph._p.get_or_add_pPr().get_or_add_defRPr().set("lang", language)
            if plan.get("direction") == "rtl":
                paragraph._p.get_or_add_pPr().set("rtl", "1")
                paragraph.alignment = PP_ALIGN.RIGHT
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

    def add_citations(slide, keys, *, color=muted, width=11.8):
        short_refs = [sources[key]["short"] for key in keys]
        if short_refs:
            box(slide, "Citations", [wording.attribution(short_refs)], 0.75, 6.72, width, 0.55, 13, color=color)

    def add_focus(slide, focus, points):
        compact = bool(points)
        left, top, width, height, size = (0.75, 2.0, 4.9, 1.45, 64) if compact else (0.75, 1.64, 11.8, 2.45, 120)
        size = min(size, int(width * 72 / len(focus["value"])))
        value = box(slide, "!!" + focus["id"], [focus["value"]], left, top, width, height,
                    size, color=accent, bold=True)
        label = box(slide, "Measure", [focus["label"]], left, 3.6 if compact else 4.35, width,
                    1.8, 22, color=muted)
        if compact:
            detail = box(slide, "Main points", points, 6.4, 2.08, 6.15, 4.15, POINT_SIZE, line_height=POINT_LINE_HEIGHT)
            if theme in ("studio", "journal"):
                detail.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
                for item in (value, label):
                    item.text_frame.paragraphs[0].alignment = PP_ALIGN.CENTER
        else:
            for item in (value, label):
                item.text_frame.paragraphs[0].alignment = PP_ALIGN.CENTER

    cover = new_slide(dark=True)
    if "opening_notes" in plan:
        cover.notes_slide.notes_text_frame.text = plan["opening_notes"]
    if theme in ("studio", "journal"):
        marked = "cover_mark" in plan
        rtl = plan.get("direction") == "rtl"
        left = 5.26 if marked and rtl else 0.75
        width = 7.29 if marked else 11.8
        size = 50 if theme == "studio" else 43
        title = box(cover, "Title", plan["title"].splitlines(), left, 1.45, width, 3.56,
                    size if marked else size + 6, bold=theme == "studio", color=paper)
        lesson_slides.middle(title, centre=False)
        if "series" in plan:
            box(cover, "Series", [plan["series"]], left, 0.69, width, 0.64, 16, bold=True, color=highlight)
        if marked:
            mark = plan["cover_mark"].strip()
            size = min(235, int(280 / len(mark)))
            tile = box(cover, "Cover mark", [mark], 0.75 if rtl else 8.43, 0.66, 4.12, 6.17,
                       size, bold=True, color=ink)
            lesson_slides.middle(tile, highlight)
    elif editorial:
        box(cover, "Title", [plan["title"]], 0.85, 1.18, 11.6, 3.55, 48, bold=True, color=paper)
    else:
        box(cover, "Title", [plan["title"]], 0.75, 2.1, 11.8, 1.75, 42, bold=True)
    if "subtitle" in plan:
        if theme in ("studio", "journal"):
            box(cover, "Subtitle", [plan["subtitle"]], left, 5.37, width, 1.36, 21, color=paper)
        elif editorial:
            box(cover, "Subtitle", [plan["subtitle"]], 0.85, 5.15, 11.6, 1.4, 22, color=highlight)
        else:
            box(cover, "Subtitle", [plan["subtitle"]], 0.75, 4.05, 11.8, 1.35, 22, color=muted)

    cited = {}
    numbered = {}
    for entry in plan["slides"]:
        dark = editorial and ("quote" in entry or entry.get("layout", {}).get("kind") in ("case", "choice"))
        slide = new_slide(dark=dark)
        numbered[len(deck.slides)] = entry
        box(slide, "Title", [entry["title"]], 0.75, 0.45, 11.8, 1.12, 29,
            bold=True, color=paper if dark else ink)
        has_chart = "chart" in entry
        pages = point_pages(entry.get("points", []), has_chart)
        points = next(pages)
        if has_chart:
            figure = entry["chart"]
            source = sources[figure["source"]]
            citation = f'{source["reference"]} {figure["location"]}'
            if "url" in source:
                citation += " " + source_url(source["url"])
            chart_data = chart_data_with_source(figure, citation)
            chart_shape = slide.shapes.add_chart(
                XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(0.75), Inches(1.7),
                Inches(7.05 if points else 11.8), Inches(4.25), chart_data,
            )
            chart_shape.name = "Exhibit"
            alt = figure.get("alt") or f'{figure["category"]} ({figure["unit"]}). ' + ". ".join(
                f"{label} {value}" for label, value in figure["values"])
            chart_shape._element.nvGraphicFramePr.cNvPr.set("descr", alt)
            chart = chart_shape.chart
            if "scale" in figure:
                chart.value_axis.minimum_scale, chart.value_axis.maximum_scale = figure["scale"]
            chart.has_title = False
            chart.has_legend = False
            for axis, caption in ((chart.category_axis, figure["category"]), (chart.value_axis, figure["unit"])):
                axis.has_title = True
                axis.axis_title.text_frame.text = caption
                axis.axis_title.text_frame.paragraphs[0].font.size = Pt(14)
                axis.tick_labels.font.size = Pt(15)
                if editorial:
                    axis.tick_labels.font.color.rgb = muted
                    axis.tick_labels.font.name = "Aptos"
            if editorial:
                chart.value_axis.has_major_gridlines = False
                if figure.get("scale") == [0, 100]:
                    chart.value_axis.major_unit = 25
            series = chart.series[0]
            series.format.fill.solid()
            series.format.fill.fore_color.rgb = accent
            if "emphasis" in figure:
                series.format.fill.fore_color.rgb = RGBColor.from_string("768991")
                index = [row[0] for row in figure["values"]].index(figure["emphasis"])
                point = series.points[index].format
                point.fill.solid()
                point.fill.fore_color.rgb = accent
                point.line.color.rgb = ink
                point.line.width = Pt(2)
            chart.plots[0].has_data_labels = True
            labels = chart.plots[0].data_labels
            labels.position = XL_LABEL_POSITION.OUTSIDE_END
            labels.font.size = Pt(16)
            if editorial:
                labels.font.name = "Aptos"
                labels.font.bold = True
                labels.font.color.rgb = ink
        if "layout" in entry:
            palette = (paper, highlight, ink) if dark else (ink, accent, paper)
            slide_layouts.draw(slide, entry["layout"], box, *palette, plan.get("direction") == "rtl")
        elif "focus" in entry:
            add_focus(slide, entry["focus"], points)
        elif "quote" in entry:
            quote = entry["quote"]
            passage = box(slide, "Excerpt", [quote["text"]], 0.85, 1.97, 11.55, 2.3 if "prompt" in quote else 3.8,
                          35, color=highlight if dark else accent)
            if "emphasis" in quote:
                line = passage.text_frame.paragraphs[0]
                line.clear()
                line.font.color.rgb = paper if dark else ink
                for i, piece in enumerate(quote["text"].partition(quote["emphasis"])):
                    if piece:
                        run = line.add_run()
                        run.text = piece
                        if i == 1:
                            run.font.bold = run.font.underline = True
                            run.font.color.rgb = highlight if dark else accent
            if "prompt" in quote:
                box(slide, "Prompt", [quote["prompt"]], 0.85, 4.38, 11.55, 1.2, 22, color=paper if dark else ink)
        else:
            add_points(slide, points, has_chart)
        exhibit = entry.get("chart") or entry.get("focus") or entry.get("quote") or entry.get("layout")
        keys = list(dict.fromkeys(citation_keys(entry)))
        cited.update(dict.fromkeys(keys))
        others = [key for key in keys if not exhibit or key not in {exhibit["source"], exhibit.get("right_source")}]
        footer_width = 11.8
        if "jump" in entry:
            footer_width = 8.52
            jump = box(slide, "Jump", [entry["jump"]["label"]], 9.48, 6.38, 3.07, 0.72,
                       16, bold=True, color=ink if dark else paper)
            lesson_slides.middle(jump, highlight if dark else accent)
        if exhibit:
            short = sources[exhibit["source"]]["short"]
            primary = f'{short}, {exhibit["location"]}'
            if "right_source" in entry.get("layout", {}):
                other = sources[exhibit["right_source"]]["short"]
                primary = f'{exhibit["headers"][1]} ({primary})'
                secondary = f'{exhibit["headers"][2]} ({other}, {exhibit["right_location"]})'
                citation = wording.attribution([primary, secondary])
            else:
                citation = wording.attribution([primary])
            box(slide, "Exhibit source", [citation], 0.75, 6.24 if others else 6.72, footer_width, 0.46, 13,
                color=paper if dark else muted)
        add_citations(slide, others, color=paper if dark else muted, width=footer_width)
        notes = [entry["notes"]] if "notes" in entry else []
        if "seconds" in entry:
            notes.append(f'{wording.duration} {entry["seconds"]} s')
        notes.extend(source_url(sources[key]["url"]) for key in keys if "url" in sources[key])
        if notes:
            slide.notes_slide.notes_text_frame.text = "\n".join(notes)
        for points in pages:
            continuation = new_slide()
            title = f"{entry['title']} ({wording.continued})"
            box(continuation, "Title", [title], 0.75, 0.45, 11.8, 1.12, 29, bold=True)
            add_points(continuation, points)
            add_citations(continuation, keys)

    refs = deque(cited)
    while refs:
        group = []
        lines = 0
        while refs and len(group) < 3:
            source = sources[refs[0]]
            count = len(point_lines(source["reference"], 14.4)) + ("url" in source)
            if group and lines + count > 12:
                break
            group.append(refs.popleft())
            lines += count
        slide = new_slide()
        box(slide, "Title", [wording.references], 0.75, 0.45, 11.8, 1.12, 29, bold=True)
        bibliography = box(slide, "Bibliography", [sources[key]["reference"] for key in group],
                           0.75, 1.85, 11.8, 4.6, 18)
        for key, paragraph in zip(group, bibliography.text_frame.paragraphs):
            if "url" in sources[key]:
                url = source_url(sources[key]["url"])
                paragraph.add_line_break()
                link = paragraph.add_run()
                link.text = url if len(url) <= 60 else sources[key]["short"] + " · " + urlsplit(url).hostname
                link.hyperlink.address = url
    lesson_slides.connect(deck, numbered)
    set_new_deck_properties(deck)
    return deck, numbered


def build(plan):
    return compose(plan)[0]


def focus_motion(deck, plan, effect):
    """Map only adjacent focus pairs to their final slide numbers, after pagination."""
    if effect not in TRANSITIONS:
        raise ValueError("Choose fade or morph")
    focus_items = (entry["focus"] for entry in plan["slides"] if "focus" in entry)
    previous = None
    transitions = {}
    for number, slide in enumerate(deck.slides, 1):
        shape = (next((shape for shape in slide.shapes if shape.name.startswith("!!")), None)
                 if any(shape.name == "Measure" for shape in slide.shapes) else None)
        if shape is None:
            previous = None
            continue
        focus = next(focus_items)
        if previous and shape.name == previous[0].name:
            prior, old = previous
            if focus["value"] != old["value"] or focus["source"] != old["source"]:
                raise ValueError(f"Slide {number}: keep the same value and source for {shape.name}")
            if shape.width == prior.width:
                raise ValueError(f"Slide {number}: add comparison points to just one side of {shape.name}")
            match = (shape.name,) if effect == "morph" else ()
            transitions[number] = (), Transition(effect, 850 if match else 400, match=match)
        previous = shape, focus
    if not transitions:
        raise ValueError("Motion requires adjacent focus slides with the same ID and a change of layout")
    return transitions


def render(plan, motion="none"):
    deck, numbered = compose(plan)
    result = BytesIO()
    deck.save(result)
    if motion != "none":
        source, result = result, BytesIO()
        effects = (lesson_slides.guiding_motion(numbered, plan.get("direction") == "rtl")
                   if motion == "guided" else focus_motion(deck, plan, motion))
        write_plan(source, result, effects)
    return result, len(deck.slides)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--motion", choices=("none", "guided", *TRANSITIONS), default="none",
                        help="Use guided reveals or fade/morph for adjacent focus pairs. Default is static.")
    args = parser.parse_args()
    if args.output.suffix.lower() != ".pptx":
        parser.error("choose a new .pptx output file")
    try:
        plan = validate(read_json(args.plan))
        result, count = render(plan, args.motion)
        with args.output.open("xb") as output:
            output.write(result.getbuffer())
    except ModuleNotFoundError as exc:
        parser.exit(1, f"Missing {exc.name}. See references/fagpresentasjon.md for installation.\n")
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    seconds = sum(slide.get("seconds", 0) for slide in plan["slides"])
    print(f"{count} slides, {seconds} s of timed notes")


if __name__ == "__main__":
    main()
