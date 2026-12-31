"""Print a blinded Norwegian review form and bring completed decisions back to the paired review."""
import argparse
from copy import deepcopy
from html import escape
from io import BytesIO
from pathlib import Path
import re

if __package__:
    from . import blind_review as blind, outcomes
else:
    import blind_review as blind
    import outcomes

LABELS = outcomes.ROOT / "tests/outcomes/reviewer.nb.json"
PILOT = LABELS.parent / "v6-pilot"


def example():
    versions = {arm: outcomes.read(PILOT / (arm + ".json")) for arm in blind.ARMS}
    return blind.presentation(blind.cases(), versions, outcomes.read(PILOT / "key.json")["candidate"])


def template(packet):
    catalog = blind.cases()
    labels = outcomes.read(LABELS)
    outcomes.require_keys(labels, catalog, "Norwegian criteria")
    outcomes.require_keys(packet, ["format", "items"], "packet")
    outcomes.require_keys(packet["items"], catalog, "questions")
    if packet["format"] != "academic-blind/1":
        raise ValueError("Use the blank review packet")
    for name, item in packet["items"].items():
        case = catalog[name]
        outcomes.require_keys(item, ["prompt", "answers", "criteria"], "task")
        if item["prompt"] != case["prompt"] or item["criteria"] != case["criteria"]:
            raise ValueError("Prompts or criteria have changed")
        outcomes.require_keys(labels[name]["criteria"], case["criteria"], "local criteria")
        outcomes.require_keys(item["answers"], blind.OPTIONS, "answers")
        for answer in item["answers"].values():
            outcomes.require_keys(answer, ["text", "decisions", "reason"], "answer")
            if (not isinstance(answer["text"], str) or not answer["text"].strip() or answer["reason"] != ""
                    or answer["decisions"] != dict.fromkeys(case["criteria"])):
                raise ValueError("Start from a blank packet with both answers")
    return outcomes.digest([packet, labels])[:16], labels


def form(packet):
    import reportlab
    from reportlab.lib.colors import HexColor, white
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.pdfgen.canvas import Canvas
    from reportlab.platypus import Paragraph

    stamp, labels = template(packet)
    root = Path(reportlab.__file__).resolve().parent / "fonts"
    for name, face in (("Review", "Vera.ttf"), ("ReviewBold", "VeraBd.ttf")):
        if name not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont(name, str(root / face)))
    ink, teal, gray, rule, pale = map(HexColor, ("#172B3B", "#00665A", "#40576A", "#BAC9CF", "#F0F7F5"))
    output = BytesIO()
    page = Canvas(output, pagesize=A4, invariant=True)
    page.setTitle("Faglig vurdering av to svar")
    page.setAuthor("Academic Skill")
    left, right = 34, A4[0] - 34
    width = right - left

    def label(x, y, value, size=9, color=teal, bold=True):
        page.setFillColor(color)
        page.setFont("ReviewBold" if bold else "Review", size)
        page.drawString(x, y, value)

    def divide(y):
        page.setStrokeColor(rule)
        page.setLineWidth(0.55)
        page.line(left, y, right, y)

    def paragraph(value, size, room, *, answer=False):
        if len(value) > 4000 or any(not c.isspace() and not pdfmetrics.getFont(
                "Review").face.charToGlyph.get(ord(c)) for c in value):
            raise ValueError("Use the original JSON review for long answers or unsupported characters")
        style = ParagraphStyle("body", fontName="Review", fontSize=size, leading=size * 1.30, textColor=ink)
        rendered = escape(value).replace("\n\n", "\n")
        if answer:
            rendered = re.sub(r"\*\*([^*\n]+)\*\*", r'<font name="ReviewBold">\1</font>', rendered)
            rendered = re.sub(r"`([^`\n]+)`", r'<font color="#00665A">\1</font>', rendered)
            rendered = re.sub(r"\[([^\]\n]+)\]\((https?://[^)\s]+)\)",
                              r'\1 <font size="8" color="#40576A">(\2)</font>', rendered)
        para = Paragraph(rendered.replace("\n", "<br/>"), style)
        para.wrap(room, A4[1])
        return para

    for number, (task, item) in enumerate(packet["items"].items(), 1):
        prefix = f"{stamp}-{task}-"
        section = labels[task]
        label(left, 804, "ACADEMIC SKILL     /     FAGLIG VURDERING", 8.5)
        label(right - 40, 804, f"{number:02} / {len(labels):02}", 9, gray)
        label(left, 769, section["title"], 20, ink)
        divide(754)
        texts = [item["prompt"], *(item["answers"][key]["text"] for key in blind.OPTIONS)]
        # Fit all three blocks together. Never truncate, split an answer between tasks or hide the rubric.
        for size in (10.5, 10, 9.5, 9):
            blocks = [paragraph(t, size, width, answer=i > 0) for i, t in enumerate(texts)]
            if sum(block.height for block in blocks) <= 323:
                break
        else:
            raise ValueError("Responses exceed the available page. Use the JSON review.")
        y = 735
        spacing = min(30, (323 - sum(block.height for block in blocks)) / 5)
        for tag, block in zip(("OPPGAVE", "SVAR A", "SVAR B"), blocks):
            label(left, y, tag, 8.5)
            y -= block.height + 6
            block.drawOn(page, left, y)
            y -= 19 + spacing
        if y < 328:
            raise ValueError("Content would touch the rubric")
        lift = min(98, max(0, y - 344))
        page.setFillColor(pale)
        page.rect(left, 302 + lift, width, 32, stroke=0, fill=1)
        label(left + 8, 315 + lift, "Oppfyller svaret kriteriet?", 10, ink)
        for letter, x in (("A", 400), ("B", 489)):
            label(x + 6, 322 + lift, "SVAR " + letter, 8)
            label(x - 1, 308 + lift, "Ja", 8, gray)
            label(x + 35, 308 + lift, "Nei", 8, gray)
        for i, (key, wording) in enumerate(section["criteria"].items()):
            base = 302 + lift - (i + 1) * 34
            question = paragraph(wording, 9, 340)
            if question.height > 31:
                raise ValueError("Shorten the translated rubric before printing")
            question.drawOn(page, left + 8, base + (34 - question.height) / 2)
            for letter, x in (("A", 400), ("B", 489)):
                for value, dx in (("ja", 0), ("nei", 38)):
                    page.acroForm.radio(name=prefix + letter + "-" + key, value=value,
                                        tooltip=f"Svar {letter} / {wording}", x=x + dx, y=base + 10,
                                        size=14, selected=False, fillColor=white, textColor=ink,
                                        borderColor=gray, borderWidth=0.8, fieldFlags="radio noToggleToOff")
            divide(base)
        label(left, 144 + lift, "Begrunn hvert svar kort med et konkret eksempel.", 9, ink)
        for index, letter in enumerate(blind.OPTIONS):
            x = left + index * (width + 12) / 2
            label(x, 127 + lift, "SVAR " + letter, 8.5)
            page.acroForm.textfield(name=prefix + letter + "-reason", x=x, y=56, width=(width - 12) / 2,
                                    height=63 + lift, fontName="Helvetica", fontSize=10, borderColor=rule,
                                    fillColor=white, textColor=ink, borderWidth=0.8, maxlen=160,
                                    tooltip="Begrunnelse for " + letter, fieldFlags="multiline")
        label(left, 33, "Velg ja eller nei for begge svarene på hver rad. Lagre en kopi når du er ferdig.",
              8, gray, False)
        label(right - 91, 33, stamp, 8, gray, False)
        page.showPage()
    page.save()
    return output.getvalue()


def decisions(packet, data):
    """Import decisions only. The original packet remains authoritative for all task and answer text."""
    from pypdf import PdfReader

    stamp, _ = template(packet)
    reader = PdfReader(BytesIO(data))
    fields = reader.get_fields() or {}
    output = deepcopy(packet)
    expected = set()
    for task, item in output["items"].items():
        for letter, record in item["answers"].items():
            prefix = f"{stamp}-{task}-{letter}-"
            for key in record["decisions"]:
                field = prefix + key
                expected.add(field)
                value = fields.get(field, {}).get("/V")
                if value not in ("/ja", "/nei"):
                    raise ValueError(f"Check the form and complete {task}, {letter}, {key}")
                record["decisions"][key] = value == "/ja"
            field = prefix + "reason"
            expected.add(field)
            reason = fields.get(field, {}).get("/V")
            if not isinstance(reason, str) or not reason.strip():
                raise ValueError(f"Explain your decision on {task}, {letter}")
            record["reason"] = str(reason).strip()
    if set(fields) != expected or len(reader.pages) != len(packet["items"]):
        raise ValueError("Use the corresponding original interactive form")
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("create", "read"))
    parser.add_argument("output", type=Path, help="New PDF for create, new review JSON for read")
    parser.add_argument("--packet", type=Path, help="Blank review.json. Defaults to the fictional pilot")
    parser.add_argument("--filled", type=Path, help="Completed PDF for read")
    args = parser.parse_args()
    try:
        packet = outcomes.read(args.packet) if args.packet else example()
        if args.action == "create" and not args.filled and args.output.suffix.lower() == ".pdf":
            payload = form(packet)
            with args.output.open("xb") as handle:
                handle.write(payload)
        elif args.action == "read" and args.filled and args.output.suffix.lower() == ".json":
            outcomes.save(args.output, decisions(packet, args.filled.read_bytes()))
        else:
            parser.error("Use create output.pdf or read output.json --filled completed.pdf")
    except (ValueError, OSError, ImportError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
