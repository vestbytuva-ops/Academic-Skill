"""Draw supplied point estimates and interval bounds as an editable, linear SVG plot."""

import argparse
import re
from decimal import ROUND_CEILING, ROUND_FLOOR, Decimal
from pathlib import Path
from xml.etree import ElementTree as ET

from forskningsdata import entries, read_json, record, text

INVALID_XML = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]")
INK = "#172d3a"
MUTED = "#465d69"
ACCENT = "#00685f"
GRID = "#d3dfe1"
MARGIN = 32
ROW_HEIGHT = 54


def label(item, field, context):
    value = text(item, field, context)
    if INVALID_XML.search(value):
        raise ValueError(f"{context}: invalid XML character in {field}")
    return " ".join(value.split())


def number(value, context):
    if type(value) not in (int, float, Decimal):
        raise ValueError(f"{context}: expected a number")
    value = Decimal(str(value))
    if not value.is_finite() or value.adjusted() > 10 or value.as_tuple().exponent < -10:
        raise ValueError(f"{context}: use finite values in a suitable unit")
    return value if value else Decimal(0)


def format_number(value, language):
    result = format(value.normalize(), "f").replace("-", "−")
    return result.replace(".", ",") if language == "nb" else result


def axis_ticks(bounds):
    """Choose a common linear axis with a legible interval and no clipped data."""
    low, high = min(bounds), max(bounds)
    if low == high:
        padding = abs(low) / 10 or Decimal(1)
        low, high = low - padding, high + padding
    target = (high - low) / 6
    magnitude = Decimal(1).scaleb(target.adjusted())
    step = next(magnitude * factor for factor in (1, 2, Decimal("2.5"), 5, 10)
                if magnitude * factor >= target)
    first = int((low / step).to_integral_value(rounding=ROUND_FLOOR))
    last = int((high / step).to_integral_value(rounding=ROUND_CEILING))
    return [step * i for i in range(first, last + 1)]


def prepare(data):
    record(data, "Figure")
    language = data.get("language", "nb")
    if language not in ("nb", "en"):
        raise ValueError("Figure: language must be nb or en")
    fields = {key: label(data, key, "Figure") for key in ("title", "axis", "category", "interval", "source")}
    reference = number(data["reference"], "reference") if "reference" in data else None
    rows = []
    for index, raw in enumerate(entries(data, "rows", "Figure"), 1):
        context = f"Row {index}"
        row = record(raw, context)
        name = label(row, "label", context)
        low, estimate, high = (number(row.get(field), f"{context}, {field}") for field in ("low", "estimate", "high"))
        if not low <= estimate <= high:
            raise ValueError(f"{context}: expected low <= estimate <= high")
        limits = " til " if language == "nb" else " to "
        values = [format_number(v, language) for v in (low, estimate, high)]
        shown = f"{values[1]}  [{values[0]}{limits}{values[2]}]"
        rows.append((name, low, estimate, high, shown))
    if not rows:
        raise ValueError("Figure: supply one or more rows")
    if len({row[0].casefold() for row in rows}) != len(rows):
        raise ValueError("Use distinct row labels")
    return language, fields, reference, rows


def element(parent, tag, **attrs):
    return ET.SubElement(parent, tag, {key.replace("_", "-"): str(value) for key, value in attrs.items()})


def draw_text(parent, x, y, value, size=16, *, anchor="start", color=INK, weight=400, **attrs):
    node = element(parent, "text", x=x, y=y, fill=color, text_anchor=anchor,
                   font_size=size, font_weight=weight, **attrs)
    node.text = value


def line(parent, x1, y1, x2, y2, color=GRID, width=1, **attrs):
    element(parent, "line", x1=x1, x2=x2, y1=y1, y2=y2, stroke=color, stroke_width=width, **attrs)


def render(data):
    language, fields, reference, rows = prepare(data)
    bounds = [value for _, low, _, high, _ in rows for value in (low, high)]
    if reference is not None:
        bounds.append(reference)
    ticks = axis_ticks(bounds)
    labels = [format_number(t, language) for t in ticks]
    tick_width = max(len(s) for s in labels) * 11 + 18
    # Allow room for wide glyphs even in a viewer with fallback fonts.
    name_width = max(195, len(fields["category"]) * 17, 17 * max(len(row[0]) for row in rows))
    plot_width = max(440, len(fields["axis"]) * 17, tick_width * (len(ticks) - 1))
    values_width = max(242, 10 * max(len(row[-1]) for row in rows), len(fields["interval"]) * 17)
    gutter = MARGIN + tick_width // 2
    left = MARGIN + name_width + tick_width // 2
    width = max(left + plot_width + gutter + values_width + MARGIN,
                len(fields["title"]) * 28 + 2 * MARGIN, len(fields["source"]) * 15 + 2 * MARGIN)
    values_x = width - MARGIN - values_width
    right = values_x - gutter
    top = 104
    bottom = top + len(rows) * ROW_HEIGHT
    height = bottom + (115 if reference is not None else 83)

    def x(value):
        return round(left + float((value - ticks[0]) / (ticks[-1] - ticks[0])) * (right - left), 4)

    svg = ET.Element("svg", {
        "xmlns": "http://www.w3.org/2000/svg", "width": str(width), "height": str(height),
        "viewBox": f"0 0 {width} {height}", "font-family": "DejaVu Sans, sans-serif",
        "role": "img", "aria-labelledby": "heading details", "xml:lang": language,
    })
    element(svg, "title", id="heading").text = fields["title"]
    description = [fields["axis"], fields["interval"], *(f"{row[0]} {row[-1]}" for row in rows), fields["source"]]
    if reference is not None:
        name = "Referanseverdi" if language == "nb" else "Reference value"
        reference_label = f"{name} {format_number(reference, language)}"
        description.append(reference_label)
    element(svg, "desc", id="details").text = ". ".join(description)
    element(svg, "rect", width=width, height=height, fill="white")
    draw_text(svg, MARGIN, 40, fields["title"], 25, weight=700)
    draw_text(svg, MARGIN, 86, fields["category"], 15, weight=700, color=MUTED)
    draw_text(svg, (left + right) / 2, 86, fields["axis"], 15, anchor="middle", weight=700, color=MUTED)
    draw_text(svg, values_x, 86, fields["interval"], 15, weight=700, color=MUTED)
    line(svg, MARGIN, top, width - MARGIN, top, INK)
    axis = element(svg, "g", id="axis")
    for tick, tick_label in zip(ticks, labels, strict=True):
        pos = x(tick)
        line(axis, pos, top, pos, bottom)
        draw_text(axis, pos, bottom + 25, tick_label, 14, anchor="middle", color=MUTED)
    if reference is not None:
        line(axis, x(reference), top, x(reference), bottom, MUTED, 2, stroke_dasharray="5 5", id="reference")

    for index, (name, low, estimate, high, shown) in enumerate(rows, 1):
        row = element(svg, "g", id=f"row-{index}")
        y = top + (index - 0.5) * ROW_HEIGHT
        draw_text(row, MARGIN, y + 6, name)
        line(row, x(low), y, x(high), y, ACCENT, 3)
        for bound in (low, high):
            line(row, x(bound), y - 6, x(bound), y + 6, ACCENT, 2)
        element(row, "circle", cx=x(estimate), cy=y, r=6, fill=ACCENT, stroke="white", stroke_width=1.5)
        draw_text(row, values_x, y + 5, shown, 15, font_family="DejaVu Sans Mono, monospace")
    line(svg, MARGIN, bottom, width - MARGIN, bottom, INK)
    if reference is not None:
        line(svg, MARGIN, bottom + 54, MARGIN + 28, bottom + 54, MUTED, 2, stroke_dasharray="5 5")
        draw_text(svg, MARGIN + 40, bottom + 59, reference_label, 14, color=MUTED)
    draw_text(svg, MARGIN, height - 23, fields["source"], 14, color=MUTED)
    return ET.tostring(svg, encoding="utf-8", xml_declaration=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        if args.output.suffix.lower() != ".svg":
            raise ValueError("Choose a new .svg file")
        content = render(read_json(args.source, parse_float=Decimal))
        with args.output.open("xb") as output:
            output.write(content)
    except (OSError, ValueError, ArithmeticError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
