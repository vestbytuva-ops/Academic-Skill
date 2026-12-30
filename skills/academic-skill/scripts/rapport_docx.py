"""Write a Word report with a native chart and its editable Excel data."""

from io import BytesIO

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.opc.constants import CONTENT_TYPE, RELATIONSHIP_TYPE
from docx.opc.packuri import PackURI
from docx.opc.part import Part, XmlPart
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Mm, Pt, RGBColor
from xlsxwriter import Workbook

from rapport_xlsx import finish_workbook
from report_labels import labels_for, observed_statistics


FONT = "Cambria"
COLORS = ("#234C67", "#C47738", "#587861", "#805E82")
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def _chart_and_workbook(data, locale):
    """Let Excel's chart and Word's chart share the same series and cell ranges."""
    buffer = BytesIO()
    rows = data["rows"]
    sheet_name = locale.data_sheet
    with Workbook(buffer, {"in_memory": True}) as book:
        sheet = book.add_worksheet(sheet_name)
        headers = [data["category"], *data["series"]]
        header = book.add_format({"bold": True, "font_name": FONT})
        body = book.add_format({"font_name": FONT})
        for column, text in enumerate(headers):
            sheet.write_string(0, column, text, header)
            labels = [str(row[column]) for row in rows]
            sheet.set_column(column, column, min(55, max(len(text), *map(len, labels)) + 3))
        for index, (label, *values) in enumerate(rows, 1):
            sheet.write_string(index, 0, label, body)
            for column, number in enumerate(values, 1):
                if number is None:
                    sheet.write_blank(index, column, None, body)
                else:
                    sheet.write_number(index, column, number, body)
        sheet.write_string(len(rows) + 2, 0, data["unit"], body)
        sheet.write_string(len(rows) + 3, 0, data["source"], body)

        chart = book.add_chart({"type": "column"})
        for column in range(1, len(headers)):
            chart.add_series({
                "name": [sheet_name, 0, column],
                "categories": [sheet_name, 1, 0, len(rows), 0],
                "values": [sheet_name, 1, column, len(rows), column],
                "fill": {"color": COLORS[(column - 1) % len(COLORS)]},
                "border": {"none": True},
            })
        axis_font = {"name": FONT, "size": 10}
        chart.set_x_axis({"num_font": axis_font, "label_position": "low"})
        chart.set_y_axis({
            "name": [sheet_name, len(rows) + 2, 0], "name_font": axis_font, "num_font": axis_font,
            "major_gridlines": {"visible": True, "line": {"color": "#D6DADD"}},
        })
        chart.set_legend({"position": "bottom", "font": axis_font})
        chart.set_chartarea({"border": {"none": True}, "fill": {"color": "#FFFFFF"}})
        chart.set_plotarea({"border": {"none": True}})
        sheet.insert_chart(0, len(headers) + 1, chart)

    workbook = BytesIO()
    chart_xml = parse_xml(finish_workbook(buffer, workbook, rows, locale.tag))
    # Word hides axes and overlays the legend when these Excel defaults are
    # implicit. Spell them out on the chart displayed in the document.
    for tag in ("c:catAx", "c:valAx"):
        axis = chart_xml.find(".//" + qn(tag))
        visible = OxmlElement("c:delete")
        visible.set("val", "0")
        axis.find(qn("c:scaling")).addnext(visible)
    for tag in ("c:title", "c:legend"):
        for layout_owner in chart_xml.iter(qn(tag)):
            overlay = OxmlElement("c:overlay")
            overlay.set("val", "0")
            layout_owner.find(qn("c:layout")).addnext(overlay)
    return chart_xml, workbook.getvalue()


def _add_chart(doc, data, locale):
    root, workbook = _chart_and_workbook(data, locale)
    package = doc.part.package
    chart = XmlPart(PackURI("/word/charts/chart1.xml"), CONTENT_TYPE.DML_CHART, root, package)
    embedded = Part(PackURI("/word/embeddings/data.xlsx"), XLSX, workbook, package)
    # The workbook serializer may already use ns0 for chart elements. Bind the
    # relationship prefix explicitly so r:id cannot shadow that chart namespace.
    external_data = parse_xml(f'<c:externalData {nsdecls("c", "r")}/>')
    external_data.set(qn("r:id"), chart.relate_to(embedded, RELATIONSHIP_TYPE.PACKAGE))
    settings = root.find(qn("c:printSettings"))
    root.insert(root.index(settings) if settings is not None else len(root), external_data)
    chart_id = doc.part.relate_to(chart, RELATIONSHIP_TYPE.CHART)
    section = doc.sections[0]
    width = section.page_width - section.left_margin - section.right_margin
    inline = parse_xml(
        f'<wp:inline {nsdecls("wp", "a", "c", "r")}>'
        f'<wp:extent cx="{width}" cy="{Inches(2.7)}"/>'
        f'<wp:docPr id="1" name="Chart"/>'
        '<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/chart">'
        f'<c:chart r:id="{chart_id}"/></a:graphicData></a:graphic></wp:inline>'
    )
    inline.docPr.set("descr", data["title"])
    paragraph = doc.add_paragraph()
    paragraph.paragraph_format.keep_with_next = True
    paragraph.add_run()._r.add_drawing(inline)


def _style_document(doc, tag):
    doc.core_properties.language = tag
    for language in doc.styles.element.xpath("./w:docDefaults/w:rPrDefault/w:rPr/w:lang"):
        language.set(qn("w:val"), tag)
    section = doc.sections[0]
    if tag == "en-US":
        section.page_width, section.page_height = Inches(8.5), Inches(11)
    else:
        section.page_width, section.page_height = Mm(210), Mm(297)
    section.left_margin = section.right_margin = Inches(0.9)
    section.top_margin = section.bottom_margin = Inches(0.85)
    for name, size in (("Normal", 11.5), ("Title", 24), ("Caption", 10)):
        style = doc.styles[name]
        style.font.name = FONT
        style.font.size = Pt(size)
        style.font.color.rgb = RGBColor.from_string("233542")
        fonts = style.element.get_or_add_rPr().rFonts
        for attribute in ("asciiTheme", "hAnsiTheme"):
            fonts.attrib.pop(qn(f"w:{attribute}"), None)
    for border in doc.styles["Title"].element.xpath("./w:pPr/w:pBdr/w:bottom"):
        border.set(qn("w:val"), "nil")
    doc.styles["Title"].paragraph_format.keep_with_next = True
    normal = doc.styles["Normal"].paragraph_format
    normal.space_after = Pt(6)
    normal.line_spacing = 1.12


def _add_table(doc, data, locale):
    headings = [data["category"], *data["series"]]
    table = doc.add_table(rows=0, cols=len(headings))
    table.style = "Light Shading Accent 1"
    for index, values in enumerate([headings, *data["rows"]]):
        row = table.add_row()
        properties = row._tr.get_or_add_trPr()
        properties.append(OxmlElement("w:cantSplit"))
        if index == 0:
            properties.append(OxmlElement("w:tblHeader"))
        for column, (cell, value) in enumerate(zip(row.cells, values)):
            paragraph = cell.paragraphs[0]
            paragraph.paragraph_format.space_after = Pt(3)
            paragraph.paragraph_format.space_before = Pt(3)
            paragraph.paragraph_format.keep_with_next = index == 0
            if column:
                paragraph.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            text = locale.number(value) if index and column else value
            paragraph.add_run(text).bold = index == 0


def write_docx(path, data):
    """Write a DOCX from the shared, validated report data."""
    doc = Document()
    locale = labels_for(data.get("language", "nb"))
    _style_document(doc, locale.tag)
    doc.core_properties.title = data["title"][:255]  # Word limits this metadata field.
    doc.core_properties.author = ""
    doc.add_paragraph(data["title"], "Title")
    if data["summary"]:
        doc.add_paragraph(data["summary"])
    for text in observed_statistics(data, locale):
        doc.add_paragraph(text)
    _add_chart(doc, data, locale)
    doc.add_paragraph(locale.caption(locale.source, data["source"]), "Caption")
    unit = doc.add_paragraph(locale.caption(locale.unit, data["unit"]), "Caption")
    unit.paragraph_format.keep_with_next = True
    _add_table(doc, data, locale)
    doc.save(path)
