"""Editable exhibits with fixed reading order. Shared citation and notes handling stays in the deck builder."""
from unicodedata import east_asian_width, combining

from forskningsdata import entries, record, text


def limited(node, key, where, units):
    value = text(node, key, where)
    width = sum(0 if combining(c) else 2 if east_asian_width(c) in ("W", "F") else 1 for c in value)
    if width > units or any(ord(c) < 32 for c in value):
        raise ValueError(f"{where}.{key}: shorten the label or move detail into notes")
    return value


def validate(layout, context):
    record(layout, context)
    kind = text(layout, "kind", context)
    for name in ("source", "location"):
        text(layout, name, context)
    common = {"kind", "source", "location"}
    if kind == "process":
        expected = common | {"stages"}
        stages = entries(layout, "stages", context)
        if not 2 <= len(stages) <= 4:
            raise ValueError(f"{context}: a process needs two to four stages")
        for number, item in enumerate(stages, 1):
            where = f"{context} stage {number}"
            if set(record(item, where)) != ({"value", "label", "to_next"} if number < len(stages)
                                             else {"value", "label"}):
                raise ValueError(f"{where}: supply a value, label and a relationship to the next stage only")
            limited(item, "value", where, 6 if len(stages) < 4 else 4)
            limited(item, "label", where, 40 if len(stages) < 4 else 25)
            if number < len(stages):
                text(item, "to_next", where)
    else:
        raise ValueError(f"{context}: unknown layout kind")
    if set(layout) != expected or kind != layout["kind"]:
        raise ValueError(f"{context}: check the fields for the {kind} layout")


def draw_process(slide, spec, box, ink, accent, rtl):
    from pptx.enum.shapes import MSO_SHAPE
    from pptx.enum.text import PP_ALIGN
    from pptx.util import Inches

    stages = spec["stages"]
    gap = 0.95
    width = (11.8 - (len(stages) - 1) * gap) / len(stages)
    for index, item in enumerate(stages):
        number = index + 1
        slot = len(stages) - number if rtl else index
        x = 0.75 + slot * (width + gap)
        size = 56 if len(stages) == 4 else 66
        size = min(size, int(width * 72 * 0.96 / len(item["value"])))
        value = box(slide, f"Stage {number}", [item["value"]], x, 2.02, width, 1.33,
                    size, bold=True, color=accent)
        label = box(slide, f"Stage label {number}", [item["label"]], x, 3.55, width, 1.9, 20, color=ink)
        for shape in (value, label):
            shape.text_frame.paragraphs[0].alignment = PP_ALIGN.CENTER
        if "to_next" in item:
            left = x - gap + 0.15 if rtl else x + width + 0.15
            arrow = slide.shapes.add_shape(MSO_SHAPE.LEFT_ARROW if rtl else MSO_SHAPE.RIGHT_ARROW,
                                           Inches(left), Inches(2.50), Inches(gap - 0.30), Inches(0.32))
            arrow.name = f"Link {number}"
            arrow.fill.solid()
            arrow.fill.fore_color.rgb = ink
            arrow.line.fill.background()
            arrow._element.nvSpPr.cNvPr.set("descr", item["to_next"])


def draw(slide, layout, box, ink, accent, paper, rtl):
    if layout["kind"] == "process":
        draw_process(slide, layout, box, ink, accent, rtl)
    else:
        raise ValueError("Unknown layout kind")
