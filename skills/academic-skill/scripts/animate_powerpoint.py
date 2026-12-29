"""Inspect slide objects or apply native PowerPoint motion to a .pptx copy."""

import argparse
from copy import copy
from dataclasses import dataclass
from itertools import count
import json
import os
from pathlib import Path
from posixpath import dirname, join, normpath
from shutil import copyfileobj
from tempfile import NamedTemporaryFile
from urllib.parse import unquote
from xml.dom import XMLNS_NAMESPACE, minidom
from xml.parsers.expat import ExpatError
from zipfile import BadZipFile, ZipFile


P = "http://schemas.openxmlformats.org/presentationml/2006/main"
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
REL = "http://schemas.openxmlformats.org/package/2006/relationships"
MC = "http://schemas.openxmlformats.org/markup-compatibility/2006"
P14 = "http://schemas.microsoft.com/office/powerpoint/2010/main"
P159 = "http://schemas.microsoft.com/office/powerpoint/2015/09/main"
PRESENTATION = "ppt/presentation.xml"
PRESENTATION_RELS = "ppt/_rels/presentation.xml.rels"

# PowerPoint preset class, preset ID, subtype and render filter.
EFFECTS = {
    "fade-in": ("entr", 10, 0, "fade"),
    "fade-out": ("exit", 10, 0, "fade"),
    "wipe-from-left": ("entr", 22, 8, "wipe(left)"),
    "wipe-from-right": ("entr", 22, 2, "wipe(right)"),
    "wipe-from-top": ("entr", 22, 1, "wipe(up)"),
    "wipe-from-bottom": ("entr", 22, 4, "wipe(down)"),
}
STARTS = {"on-click": "clickEffect", "with-previous": "withEffect", "after-previous": "afterEffect"}
TRANSITIONS = ("fade", "morph")
MORPH_OPTIONS = ("byObject", "byWord", "byChar")
MAX_MS = 2_147_483_647


@dataclass(frozen=True)
class Animation:
    target: str | int
    effect: str
    start: str
    duration_ms: int
    delay_ms: int


@dataclass(frozen=True)
class Transition:
    effect: str
    duration_ms: int
    option: str = "byObject"
    match: tuple[str, ...] = ()


def fields(value, allowed, where):
    if not isinstance(value, dict):
        raise ValueError(f"{where} must be an object.")
    extra = value.keys() - allowed
    if extra:
        raise ValueError(f"{where} has unknown fields: {', '.join(sorted(extra))}.")


def milliseconds(value, minimum, where):
    if type(value) is not int or not minimum <= value <= MAX_MS:
        raise ValueError(f"{where} must be an integer from {minimum} to {MAX_MS} milliseconds.")
    return value


def choice(value, options, where):
    if not isinstance(value, str) or value not in options:
        raise ValueError(f"{where} must be one of: {', '.join(options)}.")
    return value


def animations_from(specs, where):
    if not isinstance(specs, list):
        raise ValueError(f"{where} must be a list.")
    for index, spec in enumerate(specs, 1):
        location = f"{where}, effect {index}"
        fields(spec, {"target", "effect", "start", "duration_ms", "delay_ms"}, location)
        target = spec.get("target")
        if not (isinstance(target, str) and target.strip() or type(target) is int and target > 0):
            raise ValueError(f"{location}.target must be a shape name or a positive shape ID.")
        yield Animation(
            target,
            choice(spec.get("effect", "fade-in"), EFFECTS, f"{location}.effect"),
            choice(spec.get("start", "on-click"), STARTS, f"{location}.start"),
            milliseconds(spec.get("duration_ms", 400), 1, f"{location}.duration_ms"),
            milliseconds(spec.get("delay_ms", 0), 0, f"{location}.delay_ms"),
        )


def read_plan(path):
    data = json.loads(path.read_text(encoding="utf-8"))
    fields(data, {"slides"}, "Plan")
    if not isinstance(data.get("slides"), list) or not data["slides"]:
        raise ValueError("Plan.slides must be a non-empty list.")
    plan = {}
    for spec in data["slides"]:
        fields(spec, {"slide", "animations", "transition"}, "Slide plan")
        slide = spec.get("slide")
        if type(slide) is not int or slide < 1 or slide in plan:
            raise ValueError(f"Expected a unique positive slide number, got {slide!r}.")
        animations = tuple(animations_from(spec.get("animations", []), f"Slide {slide} animations"))
        transition = None
        if "transition" in spec:
            raw = spec["transition"]
            location = f"Slide {slide} transition"
            fields(raw, {"effect", "duration_ms", "option", "match"}, location)
            effect = choice(raw.get("effect"), TRANSITIONS, f"{location}.effect")
            if effect != "morph" and raw.keys() & {"option", "match"}:
                raise ValueError(f"{location}: option and match are only available for Morph.")
            match = raw.get("match", [])
            if (not isinstance(match, list) or ("match" in raw and not match)
                    or any(not isinstance(name, str) or not name.startswith("!!") or not name[2:].strip()
                           for name in match) or len(match) != len(set(match))):
                raise ValueError(f"{location}.match needs unique !!Name strings.")
            transition = Transition(
                effect, milliseconds(raw.get("duration_ms", 650), 1, f"{location}.duration_ms"),
                choice(raw.get("option", "byObject"), MORPH_OPTIONS, f"{location}.option"), tuple(match),
            )
            if slide == 1 and transition.effect == "morph":
                raise ValueError("Morph needs a preceding slide. Apply it to slide 2 or later.")
        if not animations and transition is None:
            raise ValueError(f"Slide {slide} needs an animation or a transition.")
        plan[slide] = animations, transition
    return plan


def read_xml(package, part, namespace, local_name):
    try:
        root = minidom.parseString(package.read(part)).documentElement
    except KeyError as exc:
        raise ValueError(f"Missing PowerPoint package part: {part}.") from exc
    if (root.namespaceURI, root.localName) != (namespace, local_name):
        raise ValueError(f"Unexpected XML in {part}. Use a standard PowerPoint .pptx.")
    return root


def slide_parts(package):
    names = package.namelist()
    if len(set(names)) != len(names):
        raise ValueError("The PowerPoint package contains duplicate part names.")
    presentation = read_xml(package, PRESENTATION, P, "presentation")
    relationships = read_xml(package, PRESENTATION_RELS, REL, "Relationships")
    slide_paths = {}
    for item in relationships.getElementsByTagNameNS(REL, "Relationship"):
        if item.getAttribute("Type") == R + "/slide" and item.getAttribute("TargetMode") != "External":
            target = unquote(item.getAttribute("Target"))
            part = target.lstrip("/") if target.startswith("/") else join(dirname(PRESENTATION), target)
            slide_paths[item.getAttribute("Id")] = normpath(part)
    parts = []
    slide_list = children(presentation, P, "sldIdLst")
    if not slide_list:
        return parts
    for item in children(slide_list[0], P, "sldId"):
        relationship_id = item.getAttributeNS(R, "id")
        if relationship_id not in slide_paths:
            raise ValueError(f"Missing slide relationship: {relationship_id}.")
        parts.append(slide_paths[relationship_id])
    if len(parts) != len(set(parts)):
        raise ValueError("Multiple slides point to the same slide part.")
    return parts


def children(parent, namespace, local_name=None):
    return [
        node for node in parent.childNodes
        if node.nodeType == node.ELEMENT_NODE and node.namespaceURI == namespace
        and (local_name is None or node.localName == local_name)
    ]


def slide_shapes(slide):
    common = children(slide, P, "cSld")
    trees = children(common[0], P, "spTree") if common else []
    if not trees:
        raise ValueError("The slide is missing its shape tree.")
    tree = trees[0]
    shapes = {}
    for props in tree.getElementsByTagNameNS(P, "cNvPr"):
        if props.parentNode.parentNode is not tree:
            shape_id, name = int(props.getAttribute("id")), props.getAttribute("name")
            shapes[shape_id, name] = {"id": shape_id, "name": name}
    return list(shapes.values())


def forced_shapes(slide):
    """Only report explicit !! pair candidates. PowerPoint can also match other objects."""
    result = {}
    for props in slide.getElementsByTagNameNS(P, "cNvPr"):
        name = props.getAttribute("name")
        if not name.startswith("!!"):
            continue
        shape = props.parentNode.parentNode
        kind = shape.localName
        if kind == "graphicFrame":
            graphics = shape.getElementsByTagNameNS("*", "graphicData")
            kind = graphics[0].getAttribute("uri").rsplit("/", 1)[-1] if graphics else "graphicFrame"
        if props.getAttribute("hidden") in {"true", "1"}:
            kind = "hidden"
        elif shape.parentNode.localName != "spTree":
            kind = "nested"
        result.setdefault(name, []).append(kind)
    return result


def morph_pairs(before, after, requested=()):
    pairs = {}
    for name in sorted(set(before) | set(after) | set(requested)):
        left, right = before.get(name, []), after.get(name, [])
        if not left or not right:
            status = "missing"
        elif len(left) > 1 or len(right) > 1:
            status = "duplicate"
        elif left != right:
            status = "type_mismatch"
        elif left[0] in {"chart", "chartEx"}:
            status = "chart_cross_fades"
        elif left[0] in {"hidden", "nested", "graphicFrame"} or not name[2:].strip():
            status = "inspect_manually"
        else:
            status = "candidate"
        pairs[name] = status
    return pairs


def transition_info(slot):
    """Read native and fallback effects without assuming prefixes or claiming playback."""
    if slot.namespaceURI == P:
        native = slot
        fallback = None
    else:
        choices = children(slot, MC, "Choice")
        alternatives = children(slot, MC, "Fallback")
        transitions = [t for branch in choices for t in children(branch, P, "transition")]
        native = transitions[0] if transitions else None
        fallback = alternatives[0] if alternatives else None
    result = {"effect": "other"}
    if native is not None:
        morph = children(native, P159, "morph")
        if morph:
            result.update(effect="morph", option=morph[0].getAttribute("option"))
        elif children(native, P, "fade"):
            result["effect"] = "fade"
        duration = native.getAttributeNS(P14, "dur")
        if duration.isascii() and duration.isdigit():
            result["duration_ms"] = int(duration)
    if fallback is not None:
        result["fallback"] = "fade" if fallback.getElementsByTagNameNS(P, "fade") else "other"
    return result


def slide_slots(slide):
    slots = {}
    for node in slide.childNodes:
        if node.nodeType != node.ELEMENT_NODE:
            continue
        items = [node]
        if (node.namespaceURI, node.localName) == (MC, "AlternateContent"):
            items = [item for branch in children(node, MC) for item in children(branch, P)]
        for item in items:
            if item.namespaceURI == P:
                slots[item.localName] = node
    return slots


def resolve_target(shapes, target):
    key = "id" if isinstance(target, int) else "name"
    matches = {shape["id"] for shape in shapes if shape[key] == target}
    if len(matches) != 1:
        issue = "is ambiguous, use a shape ID" if matches else "was not found, run inspect"
        raise ValueError(f"Target {target!r} {issue}.")
    return matches.pop()


def add(parent, name, *, namespace=P, **attributes):
    document = parent.ownerDocument
    if namespace == P and document.documentElement.prefix:
        name = f"{document.documentElement.prefix}:{name}"
    element = document.createElementNS(namespace, name)
    for key, value in attributes.items():
        element.setAttribute(key, str(value))
    parent.appendChild(element)
    return element


def time_node(parent, ids, *, delay=None, **attributes):
    node = add(parent, "cTn", id=next(ids), **attributes)
    if delay is not None:
        add(add(node, "stCondLst"), "cond", delay=delay)
    return node


def behaviour(parent, ids, shape_id, duration, **attributes):
    node = add(parent, "cBhvr")
    time_node(node, ids, dur=duration, **attributes)
    add(add(node, "tgtEl"), "spTgt", spid=shape_id)
    return node


def set_visibility(parent, ids, shape_id, visible, delay):
    change = add(parent, "set")
    node = behaviour(change, ids, shape_id, 1, fill="hold", delay=delay)
    attribute = add(add(node, "attrNameLst"), "attrName")
    attribute.appendChild(parent.ownerDocument.createTextNode("style.visibility"))
    add(add(change, "to"), "strVal", val="visible" if visible else "hidden")


def add_effect(parent, ids, animation, shape_id):
    category, preset, subtype, effect_filter = EFFECTS[animation.effect]
    node = time_node(
        add(parent, "par"), ids, delay=animation.delay_ms, presetID=preset,
        presetClass=category, presetSubtype=subtype, fill="hold", nodeType=STARTS[animation.start],
    )
    effects = add(node, "childTnLst")
    if category == "entr":
        set_visibility(effects, ids, shape_id, True, 0)
    effect = add(effects, "animEffect", transition="in" if category == "entr" else "out", filter=effect_filter)
    behaviour(effect, ids, shape_id, animation.duration_ms)
    if category == "exit":
        set_visibility(effects, ids, shape_id, False, animation.duration_ms)


def add_timing(slide, animations, shapes):
    ids = count(1)
    timing = add(slide, "timing")
    root = time_node(add(add(timing, "tnLst"), "par"), ids, dur="indefinite", restart="never", nodeType="tmRoot")
    seq = add(add(root, "childTnLst"), "seq", concurrent=1, nextAc="seek")
    main = time_node(seq, ids, dur="indefinite", nodeType="mainSeq")
    steps = add(main, "childTnLst")
    click_group = None
    for animation in animations:
        if click_group is None or animation.start == "on-click":
            start_on_entry = click_group is None and animation.start != "on-click"
            click = time_node(add(steps, "par"), ids, delay="indefinite", fill="hold")
            if start_on_entry:
                condition = add(children(click, P, "stCondLst")[0], "cond", evt="onBegin", delay=0)
                add(condition, "tn", val=main.getAttribute("id"))
            click_group = add(click, "childTnLst")
            phase, offset, length = None, 0, 0
        if phase is None or animation.start == "after-previous":
            offset += length
            group = time_node(add(click_group, "par"), ids, delay=offset, fill="hold")
            phase = add(group, "childTnLst")
            length = 0
        length = max(length, animation.delay_ms + animation.duration_ms)
        milliseconds(offset + length, 1, "Time within one animation step")
        add_effect(phase, ids, animation, resolve_target(shapes, animation.target))
    for name, event in (("prevCondLst", "onPrev"), ("nextCondLst", "onNext")):
        condition = add(add(seq, name), "cond", evt=event, delay=0)
        add(add(condition, "tgtEl"), "sldTgt")
    return timing


def add_transition(slide, transition):
    morph = transition.effect == "morph"
    duration = transition.duration_ms
    speed = "fast" if duration <= 500 else "med" if duration <= 1000 else "slow"
    wrapper = add(slide, "mc:AlternateContent", namespace=MC)
    wrapper.setAttributeNS(XMLNS_NAMESPACE, "xmlns:mc", MC)
    entry = add(wrapper, "mc:Choice", namespace=MC, Requires="p159" if morph else "p14")
    entry.setAttributeNS(XMLNS_NAMESPACE, "xmlns:p14", P14)
    native = add(entry, "transition", spd=speed)
    native.setAttributeNS(P14, "p14:dur", str(duration))
    if morph:
        entry.setAttributeNS(XMLNS_NAMESPACE, "xmlns:p159", P159)
        add(native, "p159:morph", namespace=P159, option=transition.option)
    else:
        add(native, "fade")
    fallback = add(wrapper, "mc:Fallback", namespace=MC)
    add(add(fallback, "transition", spd=speed), "fade")
    return wrapper


def update_slot(slide, name, build, replace, following):
    slots = slide_slots(slide)
    current = slots.get(name)
    if current is not None:
        if not replace:
            raise ValueError(f"Existing {name}. Use a clean copy or pass --replace-existing.")
        if any(key != name and node is current for key, node in slots.items()):
            raise ValueError(f"Existing {name} shares its compatibility block with other slide content.")
        slide.replaceChild(build(), current)
        return
    anchor = next((slots[key] for key in following if key in slots), None)
    new = build()
    if anchor is not None:
        slide.insertBefore(new, anchor)


def inspect_file(path):
    with ZipFile(path) as package:
        slides = []
        previous = {}
        for number, part in enumerate(slide_parts(package), 1):
            root = read_xml(package, part, P, "sld")
            slots = slide_slots(root)
            current = forced_shapes(root)
            info = transition_info(slots["transition"]) if "transition" in slots else None
            slides.append({
                "slide": number, "has_animation": "timing" in slots,
                "has_transition": "transition" in slots, "shapes": slide_shapes(root),
                "transition_info": info, "morph_pairs": morph_pairs(previous, current) if number > 1 else {},
            })
            previous = current
        return {"slides": slides}


def write_plan(source, output, plan, replace=False):
    """Write a new package to a distinct stream or staging path after validating every slide."""
    with ZipFile(source) as package:
        parts = slide_parts(package)
        patches = {}
        for number, (animations, transition) in plan.items():
            if number > len(parts):
                raise ValueError(f"Slide {number} does not exist. The file contains {len(parts)} slides.")
            part = parts[number - 1]
            slide = read_xml(package, part, P, "sld")
            try:
                if transition is not None:
                    if transition.effect == "morph":
                        if number < 2:
                            raise ValueError("Morph needs a preceding slide.")
                        if transition.match:
                            previous = read_xml(package, parts[number - 2], P, "sld")
                            pairs = morph_pairs(forced_shapes(previous), forced_shapes(slide), transition.match)
                            for name in transition.match:
                                if pairs[name] != "candidate":
                                    raise ValueError(f"Cannot pair {name!r}: {pairs[name]}.")
                    update_slot(slide, "transition", lambda: add_transition(slide, transition),
                                replace, ("timing", "extLst"))
                if animations:
                    shapes = slide_shapes(slide)
                    update_slot(slide, "timing", lambda: add_timing(slide, animations, shapes),
                                replace, ("extLst",))
            except ValueError as exc:
                raise ValueError(f"Slide {number}: {exc}") from exc
            doc = slide.ownerDocument
            patches[part] = doc.toxml(encoding="UTF-8", standalone=doc.standalone)
        with ZipFile(output, "w") as result:
            result.comment = package.comment
            for member in package.infolist():
                if member.filename in patches:
                    result.writestr(copy(member), patches[member.filename])
                else:
                    with package.open(member) as original, result.open(copy(member), "w") as target:
                        copyfileobj(original, target)


def apply_plan(source, output, plan, replace=False):
    if source.resolve() == output.resolve():
        raise ValueError("Choose an output .pptx distinct from the input.")
    with NamedTemporaryFile(dir=output.parent, delete=False) as temporary:
        staged = Path(temporary.name)
    try:
        write_plan(source, staged, plan, replace)
        os.replace(staged, output)
    finally:
        staged.unlink(missing_ok=True)


def pptx_path(value):
    path = Path(value)
    if path.suffix.lower() != ".pptx":
        raise argparse.ArgumentTypeError("Expected a .pptx file.")
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    inspect = commands.add_parser("inspect", help="List slides and their shape names and IDs.")
    inspect.add_argument("input", type=pptx_path)
    apply = commands.add_parser("apply", help="Add the animation plan to a new PowerPoint file.")
    apply.add_argument("input", type=pptx_path)
    apply.add_argument("plan", type=Path)
    apply.add_argument("output", type=pptx_path)
    apply.add_argument("--replace-existing", action="store_true", help="Replace only the planned timing or transition blocks.")
    args = parser.parse_args()
    try:
        if args.command == "inspect":
            print(json.dumps(inspect_file(args.input), indent=2, ensure_ascii=True))
        else:
            if args.plan.resolve() == args.output.resolve():
                raise ValueError("Choose an output .pptx distinct from the plan.")
            plan = read_plan(args.plan)
            apply_plan(args.input, args.output, plan, args.replace_existing)
            print(f"Applied motion to {len(plan)} slide(s).")
    except (OSError, ValueError, ExpatError, BadZipFile) as exc:
        parser.exit(1, f"{exc}\n")


if __name__ == "__main__":
    main()
