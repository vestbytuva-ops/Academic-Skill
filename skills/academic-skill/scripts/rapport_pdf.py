"""Typeset a labelled, searchable A4 report with a vector chart and data table."""
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab import __file__ as reportlab_path
from reportlab.graphics.shapes import Drawing, Line, Rect, String
from reportlab.lib import colors
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import CondPageBreak, LongTable, Paragraph, SimpleDocTemplate, Spacer, TableStyle
from reportlab.platypus.doctemplate import LayoutError

from report_labels import labels_for, observed_statistics


REGULAR, BOLD = "AcademicVera", "AcademicVeraBold"
PALETTE = ["#234650", "#8a5c36", "#607b6d", "#88718e"]


def register_fonts(data):
    fonts = Path(reportlab_path).parent / "fonts"
    for name, filename in ((REGULAR, "Vera.ttf"), (BOLD, "VeraBd.ttf")):
        if name not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont(name, str(fonts / filename)))
    text = [data[k] for k in ("title", "summary", "source", "unit", "category")]
    text += data["series"] + [row[0] for row in data["rows"]]
    glyphs = pdfmetrics.getFont(REGULAR).face.charWidths
    for field in text:
        for char in field:
            if not char.isspace() and ord(char) not in glyphs:
                raise ValueError(f"PDF font lacks U+{ord(char):04X} ({char}). Choose DOCX or supply a suitable font for PDF export.")


def compact_chart(data, width, labels):
    """Use a grouped horizontal chart only when every label fits at reading size."""
    rows, series = data["rows"], data["series"]
    measure = lambda value: pdfmetrics.stringWidth(value, REGULAR, 9)
    label_width = max(measure(row[0]) for row in rows) + 12
    legend_widths = [measure(name) + 27 for name in series]
    if (len(rows) > 10 or label_width > width * 0.35 or sum(legend_widths) > width
            or any("\n" in label for label in [*series, *(row[0] for row in rows)])):
        return None
    values = [value for row in rows for value in row[1:] if value is not None]
    if not values:
        return None
    low, high = min(0, min(values)), max(0, max(values))
    if low == high:
        return None
    scale = max(abs(low), abs(high))
    span = high / scale - low / scale
    right = width - 25

    def x(value):
        return label_width + (right - label_width) * (value / scale - low / scale) / span

    gap, bar = 9, 5
    group = gap + len(series) * bar
    axis_y = 17
    plot_top = axis_y + len(rows) * group
    figure = Drawing(width, plot_top + 21)
    start = 0
    for index, name in enumerate(series):
        figure.add(Rect(start, plot_top + 8, 9, 6, fillColor=colors.HexColor(PALETTE[index]), strokeColor=None))
        figure.add(String(start + 13, plot_top + 7, name, fontName=REGULAR, fontSize=9))
        start += legend_widths[index]
    figure.add(Line(x(0), axis_y, x(0), plot_top, strokeColor=colors.HexColor("#899292"), strokeWidth=.65))
    for i, (label, *numbers) in enumerate(rows):
        top = plot_top - group * i - gap / 2
        figure.add(String(0, top - len(series) * bar / 2 - 3, label, fontName=REGULAR, fontSize=9))
        for j, number in enumerate(numbers):
            if number is None:
                continue
            figure.add(Rect(min(x(0), x(number)), top - (j+1)*bar, abs(x(number)-x(0)), bar-1,
                            fillColor=colors.HexColor(PALETTE[j]), strokeColor=None))
    ticks = [low, high]
    if low < 0 < high and min(x(0)-x(low), x(high)-x(0)) > 40:
        ticks.append(0)
    for value in ticks:
        anchor = "end" if value == high else "start" if value == low else "middle"
        figure.add(String(x(value), 3, labels.number(value), textAnchor=anchor, fontName=REGULAR, fontSize=8))
    return figure


def write_pdf(path, data):
    register_fonts(data)
    labels = labels_for(data.get("language", "nb"))
    document = SimpleDocTemplate(str(path), pagesize=A4, title=data["title"], author="", lang=labels.tag,
                                 leftMargin=21*mm, rightMargin=21*mm, topMargin=19*mm, bottomMargin=19*mm)
    width = document.width - 12  # SimpleDocTemplate uses a six-point inset on each side.
    body = ParagraphStyle("Body", fontName=REGULAR, fontSize=10.5, leading=15, spaceAfter=9)
    title = ParagraphStyle("Title", parent=body, fontName=BOLD, fontSize=21, leading=25, spaceAfter=10)
    heading = ParagraphStyle("Heading", parent=body, fontName=BOLD, fontSize=12, leading=15)
    small = ParagraphStyle("Source", parent=body, fontSize=9, leading=12, textColor=colors.HexColor("#405153"))
    cell = ParagraphStyle("Cell", fontName=REGULAR, fontSize=9, leading=12)
    numeric = ParagraphStyle("Number", parent=cell, alignment=TA_RIGHT)

    def para(text, style):
        return Paragraph(escape(text).replace("\n", "<br/>"), style)

    story = [para(data["title"], title)]
    if data["summary"]:
        story.append(para(data["summary"], body))
    story.append(para(labels.caption(labels.source, data["source"]), small))
    story.extend(para(line, body) for line in observed_statistics(data, labels))
    chart = compact_chart(data, width, labels)
    story.append(CondPageBreak((chart.height if chart else 0) + 75))
    story.append(para(labels.caption(labels.unit, data["unit"]), heading))
    if chart:
        story.extend((chart, Spacer(1, 8)))
    names = [data["category"], *data["series"]]
    cells = [[para(name, ParagraphStyle("Header", parent=cell if i == 0 else numeric, fontName=BOLD))
              for i, name in enumerate(names)]]
    for label, *values in data["rows"]:
        cells.append([para(label, cell), *(para(labels.number(v), numeric) for v in values)])
    first = width * (0.45 if len(names) <= 3 else 0.32)
    table = LongTable(cells, colWidths=[first] + [(width-first)/(len(names)-1)]*(len(names)-1),
                      repeatRows=1, splitInRow=1, hAlign="LEFT")
    table.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LINEBELOW", (0, 0), (-1, 0), 0.8, colors.HexColor("#43585d")),
        ("LINEBELOW", (0, 1), (-1, -1), 0.3, colors.HexColor("#bec6c8")),
    ]))
    story.append(table)

    def footer(canvas, doc):
        canvas.setFont(REGULAR, 8)
        canvas.drawRightString(A4[0]-21*mm, 11*mm, f"{labels.page} {doc.page}")

    try:
        document.build(story, onFirstPage=footer, onLaterPages=footer)
    except LayoutError as exc:
        raise ValueError("A text block exceeds the printable page; shorten labels or split the report.") from exc
