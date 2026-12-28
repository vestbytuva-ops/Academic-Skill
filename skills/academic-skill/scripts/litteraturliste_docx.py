"""Write a standalone, editable bibliography from checked citeproc output."""

from io import BytesIO

from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Mm, Pt, RGBColor
from stildata import LOCALES, web_link
from stilvisning import visible

FORMATS = {"Emph": "italic", "Strong": "bold", "Superscript": "superscript", "Subscript": "subscript",
           "Underline": "underline", "SmallCaps": "small_caps", "Strikeout": "strike"}


def add_link(paragraph, node, flags):
    label = visible(node[1])
    target = web_link(node[2][0])
    # Only link a visible web address or a DOI to its corresponding destination.
    if not target or target not in (label, "https://doi.org/" + label):
        append_text(paragraph, node[1], flags)
        return
    link = OxmlElement("w:hyperlink")
    link.set(qn("r:id"), paragraph.part.relate_to(target, RT.HYPERLINK, is_external=True))
    run = paragraph.add_run(label)
    for flag in flags:
        setattr(run.font, flag, True)
    run.font.color.rgb = RGBColor.from_string("134B65")
    run.underline = True
    link.append(run._r)
    paragraph._p.append(link)


def append_text(paragraph, nodes, flags=()):
    for node in nodes:
        kind, data = node["t"], node.get("c")
        if kind in FORMATS:
            append_text(paragraph, data, (*flags, FORMATS[kind]))
        elif kind == "Span" and "csl-left-margin" in data[0][1]:
            paragraph.add_run(visible(data[1]).strip() + "\t")
        elif kind in ("Span", "Cite"):
            append_text(paragraph, data[1], flags)
        elif kind == "Link":
            add_link(paragraph, data, flags)
        else:
            run = paragraph.add_run(visible([node]))
            for flag in flags:
                setattr(run.font, flag, True)


def setup(doc, locale, style, *, paper_size=None):
    doc.core_properties.language = locale
    for language in doc.styles.element.xpath("./w:docDefaults/w:rPrDefault/w:rPr/w:lang"):
        language.set(qn("w:val"), locale)
    section = doc.sections[0]
    if paper_size is None:
        paper_size = "letter" if locale == "en-US" else "a4"
    if paper_size == "letter":
        section.page_width, section.page_height = Inches(8.5), Inches(11)
    elif paper_size == "a4":
        section.page_width, section.page_height = Mm(210), Mm(297)
    else:
        raise ValueError("Unknown Word page size")
    section.left_margin = section.right_margin = Inches(1)
    section.top_margin = section.bottom_margin = Inches(1)
    for name in ("Normal", "Title"):
        font = doc.styles[name].font
        font.name, font.size = "Times New Roman", Pt(12)
        font.color.rgb = RGBColor.from_string("000000")
        for attribute in ("asciiTheme", "hAnsiTheme"):
            doc.styles[name].element.get_or_add_rPr().rFonts.attrib.pop(qn("w:" + attribute), None)
    title = doc.styles["Title"]
    title.font.bold = True
    title.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title.paragraph_format.keep_with_next = True
    for border in title.element.xpath("./w:pPr/w:pBdr"):
        border.getparent().remove(border)
    bib = doc.styles.add_style("Reference entry", WD_STYLE_TYPE.PARAGRAPH)
    bib.base_style = doc.styles["Normal"]
    fmt = bib.paragraph_format
    fmt.left_indent = Inches(0.5)
    fmt.first_line_indent = Inches(-0.5)
    fmt.tab_stops.add_tab_stop(Inches(0.5))
    fmt.keep_together = True
    fmt.line_spacing = 2.0 if style == "apa7" else 1.15
    fmt.space_after = Pt(0 if style == "apa7" else 6)
    doc.core_properties.author = ""
    doc.core_properties.last_modified_by = ""
    doc.add_paragraph(LOCALES[locale].heading, "Title")


def build(output, report, *, paper_size=None):
    """Cross-check each Word paragraph against the plain preview before returning bytes."""
    doc = Document()
    preview = report["preview"]
    setup(doc, preview["locale"], report["style"]["key"], paper_size=paper_size)
    entries = output["blocks"][-1]["c"][1]
    for entry, expected in zip(entries, preview["bibliography"], strict=True):
        paragraph = doc.add_paragraph(style="Reference entry")
        for i, block in enumerate(entry["c"][1]):
            if i:
                paragraph.add_run(" ")
            append_text(paragraph, block["c"])
        if paragraph.text.split() != expected["text"].split():
            raise ValueError("Word bibliography differs from the preview")
    buffer = BytesIO()
    doc.save(buffer)
    return buffer.getvalue()
