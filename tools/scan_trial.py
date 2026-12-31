"""Build a two-page synthetic study with a real text layer and an image-only flow diagram."""
import argparse
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
import reportlab
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

FONTS = Path(reportlab.__file__).parent / "fonts"
INK, TEAL, PALE, RULE = "#132D39", "#005C5A", "#EBF4EE", "#A9C3C4"
W, H = 720, 510


def diagram():
    image = Image.new("RGB", (W * 2, H * 2), "white")
    draw = ImageDraw.Draw(image)

    def line(x, y, label, size, ink=INK, bold=False):
        face = "VeraBd.ttf" if bold else "Vera.ttf"
        font = ImageFont.truetype(str(FONTS / face), 2 * size)
        draw.text((2 * x, 2 * y), label, font=font, fill=ink)

    line(36, 26, "OBSERVATION LOG     /     02", 11, TEAL, True)
    line(36, 88, "Figure 1. Who was timed?", 26, bold=True)
    line(36, 139, "Each arrow selects people from the preceding group.", 15)
    for i, (count, label) in enumerate(((60, "Invited"), (36, "Replied"), (24, "Timed"))):
        x = 36 + i * 238
        draw.rectangle((2*x, 410, 2*(x+170), 640), fill=PALE)
        line(x + 17, 216, str(count), 36, TEAL, True)
        line(x + 17, 274, label, 16, bold=True)
        if i < 2:
            center = 2 * (x + 202)
            draw.line((center-40, 525, center+22, 525), fill=INK, width=5)
            draw.polygon([(center+18, 511), (center+39, 525), (center+18, 539)], fill=INK)
    line(36, 368, "Counts are people. Arrows show selection, not elapsed time.", 15)
    line(36, 399, "Twelve respondents did not complete a timed trial.", 15)
    line(36, 472, "SYNTHETIC SOURCE     /     No participant records", 10, TEAL)
    line(668, 472, "v", 11, TEAL)
    return image


def build(path):
    data = BytesIO()
    for name, face in (("Trial", "Vera.ttf"), ("TrialBold", "VeraBd.ttf")):
        pdfmetrics.registerFont(TTFont(name, str(FONTS / face)))
    pdf = Canvas(data, pagesize=(W, H), invariant=1)
    pdf.setAuthor("")
    pdf.setTitle("Synthetic observation log")

    def text(x, y, label, size=13, color=INK, bold=False):
        pdf.setFillColor(color)
        pdf.setFont("TrialBold" if bold else "Trial", size)
        pdf.drawString(x, H - y, label)

    text(36, 40, "OBSERVATION LOG     /     01", 11, TEAL, True)
    lines = [
        (36, "Recruitment", "We invited 60 people. Of those, 36", "replied. The survey measured interest.", "A reply was not a completed trial."),
        (372, "Outcome", "Only 24 respondents were timed.", "Each completed two route tasks.", "Lower times mean faster completion."),
    ]
    # Interleave the two columns in the content stream on purpose.
    for i in range(4):
        for x, *column in lines:
            text(x, [103, 133, 154, 175][i], column[i], 17 if i == 0 else 13, INK, i == 0)
    text(36, 227, "Table 1. Average completion time", 16, TEAL, True)
    pdf.setFillColor(PALE)
    pdf.rect(36, H-314, 648, 68, fill=1, stroke=0)
    text(50, 285, "Timed group", 13, INK, True)
    text(292, 267, "Mean time (minutes)", 12, TEAL, True)
    for x, name, value in [(50, "", "24 people"), (245, "Task A", "8.0"), (389, "Task B", "6.5"),
                           (534, "B minus A*", "−1.5")]:
        text(x, 301, name, 12, INK, True)
        text(x, 345, value, 15, INK, True)
    pdf.setStrokeColor(RULE)
    pdf.line(220, H-276, 684, H-276)
    pdf.line(220, H-246, 220, H-360)
    pdf.line(36, H-360, 684, H-360)
    text(36, 392, "* Same 24 people. A negative change means less time spent on Task B.", 13)
    text(36, 419, "The tasks differed in length. No effect of practice was isolated.", 13)
    text(36, 483, "SYNTHETIC SOURCE     /     No participant records", 10, TEAL)
    text(668, 483, "iv", 11, TEAL)
    pdf.showPage()
    with diagram() as image:
        pdf.drawImage(ImageReader(image), 0, 0, W, H)
    pdf.showPage()
    pdf.save()
    with path.open("xb") as target:
        target.write(data.getvalue())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    build(parser.parse_args().output)
