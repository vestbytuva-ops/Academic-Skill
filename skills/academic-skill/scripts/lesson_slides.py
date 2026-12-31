"""Editable, linked teaching slides and opt-in, presenter-paced PowerPoint effects."""
from animate_powerpoint import Animation, Transition
from forskningsdata import KEY, entries, record, text
from search_lab import trace


def validate_link(link, context, limit, limited):
    if set(record(link, context)) != {"label", "target"}:
        raise ValueError(f"{context}: give a short label and a local slide target")
    limited(link, "label", context, limit)
    if not KEY.fullmatch(text(link, "target", context)) or link["target"].strip() != link["target"]:
        raise ValueError(f"{context}: expected a local slide ID")


def validate_paths(plan, limited):
    ids, links = set(), []
    for i, entry in enumerate(plan["slides"], 1):
        if "id" in entry:
            key = text(entry, "id", f"Slide {i}")
            if not KEY.fullmatch(key) or key != entry["id"] or key in ids:
                raise ValueError(f"Slide {i}: use a distinct local slide ID")
            ids.add(key)
        layout = entry.get("layout", {})
        options = layout["options"] if layout.get("kind") == "choice" else []
        if "jump" in entry:
            validate_link(entry["jump"], f"Slide {i} jump", 19, limited)
            options = [*options, entry["jump"]]
        for option in options:
            links.append((i, entry.get("id"), option["target"]))
    for i, origin, target in links:
        if target not in ids or origin == target:
            raise ValueError(f"Slide {i}: link to the ID of a different content slide")


def validate_layout(layout, context, limited):
    if layout["kind"] == "choice":
        limited(layout, "prompt", context, 70 if "example" in layout else 98)
        options = entries(layout, "options", context)
        if len(options) not in (2, 3):
            raise ValueError(f"{context}: supply two or three choices")
        for option in options:
            validate_link(option, context, 32, limited)
        if (len({o["target"] for o in options}) != len(options)
                or len({o["label"].strip().casefold() for o in options}) != len(options)):
            raise ValueError(f"{context}: use distinct labels and destinations")
        if "example" in layout:
            limited(layout, "example", context, 28)
            return {"prompt", "options", "example"}
        return {"prompt", "options"}
    values = entries(layout, "values", context)
    if not 3 <= len(values) <= 9:
        raise ValueError(f"{context}: show three to nine sorted values")
    result = trace(values, layout.get("target"))
    if any(len(str(v)) > 3 for v in (*values, result["target"])):
        raise ValueError(f"{context}: use integers of at most three characters")
    step = layout.get("step")
    if type(step) is not int or not 1 <= step <= result["probes"]:
        raise ValueError(f"{context}: this search has {result['probes']} steps")
    limited(layout, "reason", context, 68)
    return {"values", "target", "step", "reason"}


def middle(shape, fill=None, *, centre=True, code=False):
    from pptx.enum.text import MSO_ANCHOR, PP_ALIGN

    frame = shape.text_frame
    frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    frame.margin_top = frame.margin_bottom = 0
    if fill is not None:
        shape.fill.solid()
        shape.fill.fore_color.rgb = fill
    for para in frame.paragraphs:
        para.space_after = 0
        if centre:
            para.alignment = PP_ALIGN.CENTER
        if code:
            para.font.name = "Consolas"
            para._p.get_or_add_pPr().set("rtl", "0")
    return shape


def draw_choice(slide, layout, box, ink, accent, paper, rtl):
    lead, side = (7.28, 0.75) if rtl else (0.75, 6.72)
    if "example" in layout:
        middle(box(slide, "Example", [layout["example"]], lead, 2.12, 5.27, 0.65,
                   22, color=ink, bold=True), centre=False)
    start = 2.81 if "example" in layout else 1.66
    prompt = box(slide, "Question", [layout["prompt"]], lead, start, 5.27, 5.93 - start,
                 29, color=accent, bold=True)
    middle(prompt, centre=False)
    options = layout["options"]
    step = 1.37
    top = 3.81 - step * len(options) / 2
    for i, option in enumerate(options):
        label = option["label"]
        symbol = "←" if rtl else "→"
        caption = f"{label}   {symbol}"
        shape = box(slide, f"Choice {i + 1}", [caption], side, top + i * step, 5.83, 1.14,
                    21, color=paper, bold=True)
        middle(shape, ink)


def draw_search(slide, spec, box, ink, accent, paper, rtl):
    from pptx.enum.text import PP_ALIGN
    from pptx.util import Pt

    values, target = spec["values"], spec["target"]
    state = trace(values, target)["steps"][spec["step"] - 1]
    mid, lo, hi = state["mid"], state["lo"], state["hi"]
    value = state["value"]
    left = value < target
    gap = 0.09
    width = (11.8 - (len(values) - 1) * gap) / len(values)

    # Keep the mathematical axis in increasing index order even in an RTL talk.
    def x(index):
        return 0.75 + (width + gap) * index

    def code(name, caption, left_edge, top, w, h, size, color, fill=None, align=PP_ALIGN.CENTER):
        shape = box(slide, name, [caption], left_edge, top, w, h, size, bold=True, color=color)
        middle(shape, fill, code=True)
        shape.text_frame.paragraphs[0].alignment = align
        if align == PP_ALIGN.RIGHT:
            shape.text_frame.margin_right = Pt(13)
        return shape

    code("Search interval", f"lo = {lo}    hi = {hi}", 0.75, 1.61, 7.5, 0.43, 19, ink, align=PP_ALIGN.LEFT)
    code("Search target", f"x = {target}", 8.40, 1.61, 4.15, 0.43, 19, ink, align=PP_ALIGN.RIGHT)
    code("!!Probe", f"mid={mid}", x(mid), 2.07, width, 0.47, 18, accent)
    for index, number in enumerate(values):
        active = lo <= index < hi
        background = (accent if index == mid else ink) if active else None
        color = paper if active else ink
        size = min(44, int(width * 72 / (0.7 * len(str(number)))))
        code(f"Value {index}", str(number), x(index), 2.60, width, 1.21, size, color, background)
        code(f"Index {index}", f"[{index}]", x(index), 3.89, width, 0.48, 16, ink)

    relation = "<" if left else "≥"
    update = f"lo = {state['next_lo']}" if left else f"hi = {state['next_hi']}"
    size = 26 if len(str(value)) + len(str(target)) > 4 else 31
    code("Search test", f"{value} {relation} {target}", 0.75, 4.67, 2.45, 1.32, size, ink, align=PP_ALIGN.LEFT)
    code("Search update", update, 3.37, 4.67, 2.73, 1.32, 30, accent, align=PP_ALIGN.LEFT)
    middle(box(slide, "Reason", [spec["reason"]], 6.38, 4.61, 6.17, 1.45, 21, color=ink), centre=False)


def connect(deck, numbered):
    destinations = {entry["id"]: deck.slides[n - 1] for n, entry in numbered.items() if "id" in entry}
    for number, entry in numbered.items():
        layout = entry.get("layout", {})
        links = {}
        if layout.get("kind") == "choice":
            links = {f"Choice {i}": o["target"] for i, o in enumerate(layout["options"], 1)}
        if "jump" in entry:
            links["Jump"] = entry["jump"]["target"]
        if links:
            shapes = {s.name: s for s in deck.slides[number - 1].shapes}
            for name, target in links.items():
                shapes[name].click_action.target_slide = destinations[target]


def guiding_motion(numbered, rtl=False):
    """Resolve effects after text pagination. One click corresponds to one teaching move."""
    result = {}
    wipe = "wipe-from-right" if rtl else "wipe-from-left"
    for number, entry in numbered.items():
        layout = entry.get("layout", {})
        kind = layout.get("kind")
        effects = []
        transition = None

        def reveal(name, effect="fade-in", start="on-click", duration=320):
            effects.append(Animation(name, effect, start, duration, 0))

        if kind == "search":
            prior = numbered.get(number - 1, {}).get("layout", {})
            if (prior.get("kind") == "search" and layout["step"] == prior["step"] + 1
                    and all(prior[key] == layout[key] for key in ("values", "target", "source"))):
                transition = Transition("morph", 720, match=("!!Probe",))
            reveal("Search test")
            reveal("Search update", "wipe-from-left", "after-previous", 440)
            reveal("Reason", "fade-in", "with-previous", 440)
        elif kind == "process":
            for i in range(2, len(layout["stages"]) + 1):
                reveal(f"Link {i - 1}", wipe, duration=420)
                reveal(f"Stage {i}", start="after-previous")
                reveal(f"Stage label {i}", start="with-previous")
        elif kind == "timeline":
            for i in range(2, len(layout["events"]) + 1):
                reveal(f"When {i}", wipe)
                reveal(f"Event {i}", start="with-previous")
        elif kind == "case":
            for i in (1, 2):
                reveal(f"Explanation {i}")
                reveal(f"Test {i}", start="after-previous")
        elif "prompt" in entry.get("quote", {}):
            reveal("Prompt")
        if effects:
            result[number] = (tuple(effects), transition)
    if not result:
        raise ValueError("Guided motion requires a search, process, timeline, case or quote with a prompt")
    return result
