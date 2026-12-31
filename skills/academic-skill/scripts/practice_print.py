"""Optional, local A4 layout for a practice sheet. Render only the selected view."""
from html import escape
from io import BytesIO
from pathlib import Path
from unicodedata import normalize


class PrintUnavailable(ValueError):
    """Report a safe fallback without echoing notes or local paths."""


def print_sheet(data):
    try:
        import reportlab
        from reportlab.lib.colors import HexColor
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import ParagraphStyle
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont
        from reportlab.platypus import Flowable, KeepTogether, Paragraph, SimpleDocTemplate
        from reportlab.platypus.doctemplate import LayoutError
    except ImportError as exc:
        raise PrintUnavailable("PDF needs ReportLab. Omit --pdf for editable Markdown.") from exc

    # Use only fonts shipped with ReportLab. Reject missing glyphs before creating an output folder.
    base = Path(reportlab.__file__).resolve().parent / "fonts"
    regular, bold = "StudyText", "StudyStrong"
    for name, filename in [(regular, "Vera.ttf"), (bold, "VeraBd.ttf")]:
        if name not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont(name, str(base / filename)))

    def safe(value, font=regular):
        value = normalize("NFC", " ".join(value.split()))
        glyphs = pdfmetrics.getFont(font).face.charToGlyph
        if any(not glyphs.get(ord(c)) for c in value):
            raise PrintUnavailable("PDF font lacks a character. Omit --pdf and print the Markdown with suitable fonts.")
        return escape(value, quote=False)

    ink, accent, rule = (HexColor(s) for s in ("#182C3B", "#095F63", "#9BB1B7"))
    heading = ParagraphStyle("title", fontName=bold, fontSize=19, leading=24, textColor=ink,
                             spaceAfter=12, splitLongWords=True)
    kind = ParagraphStyle("kind", fontName=bold, fontSize=11, leading=15, textColor=accent,
                          spaceBefore=10, spaceAfter=4, keepWithNext=True)
    prompt = ParagraphStyle("prompt", fontName=regular, fontSize=12, leading=17, textColor=ink,
                            spaceAfter=5, allowOrphans=False, allowWidows=False)
    detail = ParagraphStyle("detail", fontName=regular, fontSize=10, leading=14, textColor=ink,
                            spaceAfter=5, allowOrphans=False, allowWidows=False)

    class WritingLines(Flowable):
        def wrap(self, available, height):
            self.width, self.height = available, 66
            return self.width, self.height

        def draw(self):
            self.canv.setStrokeColor(rule)
            self.canv.setLineWidth(0.5)
            for offset in (6, 26, 46):
                self.canv.line(0, offset, self.width, offset)

    def page(canvas, doc):
        canvas.saveState()
        canvas.setStrokeColor(accent)
        canvas.setLineWidth(1.6)
        canvas.line(48, A4[1] - 33, A4[0] - 48, A4[1] - 33)
        canvas.setFillColor(accent)
        canvas.setFont(bold, 9)
        canvas.drawRightString(A4[0] - 48, 27, str(doc.page))
        canvas.restoreState()

    title, label, sections = data
    story = [Paragraph(safe(label, bold), kind), Paragraph(safe(title, bold), heading)]
    for section, blocks in sections:
        questions_only = len(blocks) == 1
        group = [Paragraph(safe(section, bold), kind)]
        for role, text in blocks:
            if role:
                prefix = f'<font name="{bold}" color="#095F63">{safe(role, bold)}</font>'
                group.append(Paragraph(f"{prefix} &#160; {safe(text)}", detail))
            else:
                group.append(Paragraph(safe(text), prompt))
        if questions_only:
            group.append(WritingLines())
        # Keep a prompt with its writing space or complete solution if it fits on a fresh page.
        # ReportLab still permits an unusually long solution to span multiple pages.
        story.append(KeepTogether(group))

    stream = BytesIO()
    doc = SimpleDocTemplate(stream, pagesize=A4, leftMargin=42, rightMargin=42, topMargin=40,
                            bottomMargin=42, title="Practice", author="Academic Skill")
    try:
        doc.build(story, onFirstPage=page, onLaterPages=page)
    except LayoutError as exc:
        raise PrintUnavailable("Content does not fit. Shorten headings or export without --pdf.") from exc
    return stream.getvalue()
