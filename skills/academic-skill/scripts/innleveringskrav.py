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


# Keep a hyphenated word, an apostrophe and a decimal together. The count
# is reproducible for extracted prose, but individual editors can differ.
WORD = re.compile(r"[^\W_]+(?:(?:[-‐‑'’]|(?<=\d)[.,](?=\d))[^\W_]+)*")


def count_words(text):
    return len(WORD.findall(unicodedata.normalize("NFC", text)))


def excluded_sections(manuscript, rule, review):
    """Exclude a section through its last subsection. Never guess where to stop."""
    skipped = set()
    uncertain = False
    by_title = headings(manuscript)
    for index, value in enumerate(entries(rule, "exclude_sections", "Words"), 1):
        matches = by_title.get(heading_key(value), [])
        if len(matches) != 1:
            review.append({"code": "exclusion_ambiguous" if matches else "exclusion_unlocated",
                           "exclusion": index, "locations": [manuscript.blocks[i].location for i in matches]})
            uncertain = True
            continue
        start = matches[0]
        skipped.add(start)
        level = manuscript.blocks[start].level
        for i in range(start + 1, len(manuscript.blocks)):
            if 0 < manuscript.blocks[i].level <= level:
                break
            skipped.add(i)
    return skipped, uncertain


def word_count(manuscript, rule, result):
    fields(rule, ("min", "max", "include_headings", "include_tables", "exclude_sections"), "Words")
    for bound in ("min", "max"):
        if bound in rule and (type(rule[bound]) is not int or rule[bound] < 0):
            raise ValueError(f"Words: {bound} must be a non-negative integer")
    lower, upper = rule.get("min", 0), rule.get("max")
    if upper is not None and lower > upper:
        raise ValueError("Words: minimum exceeds maximum")
    for flag in ("include_headings", "include_tables"):
        if flag in rule and type(rule[flag]) is not bool:
            raise ValueError(f"Words: {flag} must be true or false")
    skipped, uncertain = excluded_sections(manuscript, rule, result["review"])
    counts = {"body": 0, "headings": 0, "tables": 0}
    excluded = 0
    for index, block in enumerate(manuscript.blocks):
        if index in skipped:
            excluded += count_words(block.text)
            continue
        part = "headings" if block.level else "tables" if block.table else "body"
        counts[part] += count_words(block.text)
    total = counts["body"] + sum(counts[key] for key in ("headings", "tables") if rule.get("include_" + key, True))
    status = "unknown" if uncertain else "measured"
    if "min" in rule or "max" in rule:
        if uncertain or result["scope"] != "complete":
            status = "unknown"
        elif total < lower:
            status = "below"
        elif upper is not None and total > upper:
            status = "above"
        else:
            status = "within"
    result["words"] = {"count": total, "parts": counts, "status": status}
    if "exclude_sections" in rule:
        result["words"]["excluded_section_words"] = excluded
    if status not in ("within", "measured"):
        issue = {"code": "words_" + status}
        if status == "above":
            issue["difference"] = total - upper
        if status == "below":
            issue["difference"] = lower - total
        result["review"].append(issue)


def apply(manuscript, plan, result):
    fields(plan, ("sections", "words"), "Requirements")
    if not plan:
        raise ValueError("Empty requirements")
    check_sections(manuscript, plan, result)
    word_count(manuscript, plan.get("words", {}), result)
