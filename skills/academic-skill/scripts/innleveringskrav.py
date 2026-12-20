"""Evaluate explicit submission requirements. Keep text matches separate from assessment."""

import re
import unicodedata

from forskningsdata import entries, record, unique_id


def fields(data, allowed, context):
    record(data, context)
    if data.keys() - set(allowed):
        raise ValueError(f"{context}: expected only {', '.join(allowed)}")


def heading_key(value):
    if not isinstance(value, str):
        raise ValueError("Expected heading text")
    clean = " ".join(unicodedata.normalize("NFC", value).casefold().split()).strip("*_")
    clean = re.sub(r"^\d+(?:\.\d+)*[.)]?\s+", "", clean)
    if not clean:
        raise ValueError("Expected non-empty heading text")
    return clean


def headings(manuscript):
    by_title = {}
    for i, block in enumerate(manuscript.blocks):
        if block.level:
            by_title.setdefault(heading_key(block.text), []).append(i)
    return by_title


def section_state(manuscript, found, scope):
    if not found:
        return "missing" if scope == "complete" and manuscript.format in ("md", "docx") else "unknown"
    if len(found) != 1:
        return "ambiguous"
    index = found[0]
    level = manuscript.blocks[index].level
    for block in manuscript.blocks[index + 1:]:
        if not block.level:
            return "located"
        if block.level <= level:
            break
    return "empty" if scope == "complete" else "unknown"


def check_sections(manuscript, plan, result):
    by_title = headings(manuscript)
    sections = {}
    for rule in entries(plan, "sections", "Requirements"):
        fields(rule, ("id", "titles"), "Section")
        key = unique_id(rule, sections, "Section")
        titles = {heading_key(v) for v in entries(rule, "titles", key)}
        if not titles:
            raise ValueError(f"{key}: provide at least one title")
        found = sorted(i for title in titles for i in by_title.get(title, []))
        locations = [manuscript.blocks[i].location for i in found]
        state = section_state(manuscript, found, result["scope"])
        sections[key] = {"status": state, "locations": locations}
        if state != "located":
            result["review"].append({"code": "section_" + state, "check": key, "locations": locations})
    result["sections"] = sections


def apply(manuscript, plan, result):
    fields(plan, ("sections",), "Requirements")
    if not plan:
        raise ValueError("Empty requirements")
    check_sections(manuscript, plan, result)
