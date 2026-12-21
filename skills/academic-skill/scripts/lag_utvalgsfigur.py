"""Draw an original, accessible selection diagram from checked local counts."""

import argparse
from pathlib import Path
from xml.etree import ElementTree as ET

from forskningsdata import read_json, write_new
from sjekk_litteraturutvalg import audit
from utvalgsflyt import LANGUAGES, OPEN, STAGES, is_open, labels, reconcile, summary

INK, SOFT, TEAL = "#142F46", "#486173", "#096459"
PAPER, WHITE = "#F8FAF9", "#FFFFFF"
AMBER = "#8A4509"
FONT = "DejaVu Sans, Arial, sans-serif"


def shape(parent, tag, **attributes):
    return ET.SubElement(parent, tag, {k.replace("_", "-"): str(v) for k, v in attributes.items()})


def label(parent, x, y, content, size=17, color=INK, *, bold=False, end=False):
    shape(parent, "text", x=x, y=y, font_family=FONT, font_size=size, fill=color,
          font_weight="bold" if bold else "normal", text_anchor="end" if end else "start").text = str(content)


def box(parent, x, y, width, height, fill, stroke="none", corner=10):
    shape(parent, "rect", x=x, y=y, width=width, height=height, rx=corner, fill=fill, stroke=stroke)


def row(parent, key, words, counts, x, top, width, *, final=False):
    group = shape(parent, "g", id=key)
    color = WHITE if final else INK
    box(group, x, top, width, 72, TEAL if final else WHITE, TEAL if final else "#C6D4D8")
    label(group, x + 20, top + 43, words[key], 19, color, bold=True)
    label(group, x + width - 20, top + 46, counts[key], 29, color if final else TEAL, bold=True, end=True)


def outcomes(root, keys, words, counts, x, center, width):
    visible = [key for key in keys if key not in OPEN or counts[key]]
    if not visible:
        return
    height = len(visible) * 34 + 14
    top = center - height // 2
    shape(root, "path", d=f"M{x-56} {center}h56", stroke="#6C8792", stroke_width=2, fill="none")
    shape(root, "path", d=f"M{x-10} {center-5}l10 5-10 5", fill="#6C8792")
    box(root, x, top, width, height, "#EFF3F4")
    for index, key in enumerate(visible):
        group = shape(root, "g", id=key)
        y = top + 7 + index * 34
        pending = key in OPEN
        if pending:
            box(group, x + 6, y, width - 12, 34, "#FDEBCF", corner=6)
        label(group, x + 17, y + 23, words[key], 16, AMBER if pending else SOFT)
        label(group, x + width - 17, y + 24, counts[key], 19, AMBER if pending else INK, bold=True, end=True)


def diagram(report, language="nb"):
    counts = reconcile(report)
    words = labels(language)
    status = "open" if is_open(counts) else "closed"
    extra = max(0, len(str(max(counts.values()))) - 4)
    left, right = 454 + 22 * extra, 424 + 15 * extra
    side = 40 + left + 56
    width, height = side + right + 40, 950
    root = ET.Element("svg", xmlns="http://www.w3.org/2000/svg", width=str(width), height=str(height),
                      viewBox=f"0 0 {width} {height}", role="img", **{"aria-labelledby": "title description",
                                                                    "xml:lang": language})
    shape(root, "title", id="title").text = words["title"]
    shape(root, "desc", id="description").text = summary(counts, language)
    box(root, 0, 0, width, height, PAPER, corner=0)
    box(root, 40, 40, 6, 68, TEAL, corner=3)
    label(root, 66, 68, words["title"], 32, bold=True)
    label(root, 66, 104, words[status], 19, AMBER if status == "open" else TEAL, bold=True)
    for i, (stage, keys) in enumerate(STAGES):
        top = 147 + i * 128
        last = stage == "included_reports"
        row(root, stage, words, counts, 40, top, left, final=last)
        if not last:
            mid = 40 + left // 2
            shape(root, "path", d=f"M{mid} {top+72}v46", stroke=TEAL, stroke_width=2, fill="none")
            shape(root, "path", d=f"M{mid-6} {top+115}l6 11 6-11", fill=TEAL)
            outcomes(root, keys, words, counts, side, top + 36, right)
    row(root, "included_studies", words, counts, side, top, right, final=True)
    label(root, 40, height - 42, words["note"], 17, SOFT)
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("log", type=Path, help="Selection log with searches and records")
    parser.add_argument("output", type=Path, help="New SVG file")
    parser.add_argument("--language", choices=LANGUAGES, default="nb")
    args = parser.parse_args()
    try:
        report = audit(read_json(args.log))
        svg = diagram(report, args.language)
        write_new(args.output, svg, ".svg")
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(summary(reconcile(report), args.language))
    if report["review"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
