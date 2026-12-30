"""Evaluate explicit submission requirements. Keep text matches separate from assessment."""

import re
import unicodedata

from forskningsdata import entries, record, text, unique_id
from kildetekst import Document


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


def excluded_sections(manuscript, rule, review, context="words"):
    """Exclude a section through its last subsection. Never guess where to stop."""
    skipped = set()
    uncertain = False
    by_title = headings(manuscript)
    for index, value in enumerate(entries(rule, "exclude_sections", context), 1):
        matches = by_title.get(heading_key(value), [])
        if len(matches) != 1:
            review.append({"code": "exclusion_ambiguous" if matches else "exclusion_unlocated",
                           "check": context, "exclusion": index,
                           "locations": [manuscript.blocks[i].location for i in matches]})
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
    if manuscript.format in ("pdf", "txt") and not all(rule.get(key, True) for key in
                                                       ("include_headings", "include_tables")):
        result["review"].append({"code": "word_scope_unsupported"})
        uncertain = True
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


ASSESSMENTS = ("met", "partial", "missing", "unknown", "not_applicable")


MOVES = ("claim", "evidence", "reasoning", "alternative", "limitation", "condition", "verification", "judgment")


def check_moves(item, key, row, positions, document, review):
    """Locate each selected part of an argument. One sentence can serve several purposes."""
    expected = entries(item["basis"], "requires", key)
    if any(role not in MOVES for role in expected) or len(set(expected)) != len(expected):
        raise ValueError(f"{key}: choose distinct roles from {', '.join(MOVES)}")
    if row["recorded"] == "not_applicable":
        return True
    anchors = []
    covered = set()
    for source in entries(item, "steps", key):
        fields(source, ("role", "quote", "location"), key)
        role = text(source, "role", key)
        if role not in MOVES:
            raise ValueError(f"{key}: unknown reasoning role")
        location = text(source, "location", key)
        quote = text(source, "quote", key)
        found = location in positions and document.locate(quote, positions[location])["status"] == "exact"
        anchor = {"role": role, "located": found}
        if found:
            anchor["location"] = location
            covered.add(role)
        else:
            review.append({"code": "criterion_move", "check": key})
        anchors.append(anchor)
    missing = [role for role in expected if role not in covered]
    row.update(steps=anchors, unlocated=missing)
    if missing:
        review.append({"code": "criterion_gap", "check": key})
    return not missing and all(a["located"] for a in anchors)


def criterion_basis(item, key, row, review):
    """Keep a reader's interpretation distinct from the person who set a requirement."""
    basis = item["basis"]
    fields(basis, ("origin", "locator", "observable", "requires"), key)
    origin = text(basis, "origin", key)
    if origin not in ("teacher", "official", "advice"):
        raise ValueError(f"{key}: choose teacher, official or advice")
    if origin != "advice" or "locator" in basis:
        text(basis, "locator", key)
    text(basis, "observable", key)
    row["origin"] = origin
    if row["recorded"] not in ("met", "partial"):
        return True
    gaps = []
    if "quote" not in item:
        gaps.append("criterion_anchor")
    if "reason" not in item:
        gaps.append("criterion_reason")
    review.extend({"code": code, "check": key} for code in gaps)
    return not gaps


def check_criteria(manuscript, plan, result):
    """Validate a reader's assessment. A cited paragraph alone cannot award a grade."""
    criteria = {}
    positions = {block.location: i for i, block in enumerate(manuscript.blocks, 1)}
    document = None
    for item in entries(plan, "criteria", "Requirements"):
        fields(item, ("id", "requirement", "status", "location", "quote", "reason", "action", "basis", "steps"), "Criterion")
        key = unique_id(item, criteria, "Criterion")
        text(item, "requirement", key)
        assessment = item.get("status", "unknown")
        if assessment not in ASSESSMENTS:
            raise ValueError(f"{key}: status must be one of {', '.join(ASSESSMENTS)}")
        for name in ("reason", "action", "location"):
            if name in item:
                text(item, name, key)
        state = assessment
        row = {"recorded": assessment}
        if assessment not in ("met", "partial") and ("location" in item or "quote" in item):
            raise ValueError(f"{key}: locations and quotes require met or partial")
        if assessment in ("met", "partial"):
            location = text(item, "location", key)
            if location in positions:
                row["location"] = location
            else:
                result["review"].append({"code": "location_unknown", "check": key})
                state = "unknown"
            if "quote" in item:
                if document is None:
                    document = Document(tuple(b.text for b in manuscript.blocks))
                hit = document.locate(text(item, "quote", key), positions.get(location))
                candidates = hit.get("other_pages", hit["pages"])
                if hit["status"] != "exact" or location not in positions:
                    state = "unknown"
                    result["review"].append({"code": "recheck_quote", "check": key,
                                             "locations": [manuscript.blocks[i-1].location for i in candidates]})
                row["quote"] = {"wrong_page": "moved"}.get(hit["status"], hit["status"])
                if hit["status"] == "exact" and location not in positions:
                    row["quote"] = "moved"
        elif assessment in ("missing", "not_applicable"):
            text(item, "reason", key)
            if assessment == "missing" and result["scope"] != "complete":
                state = "unknown"
        if "basis" in item and not criterion_basis(item, key, row, result["review"]):
            state = "unknown"
        if "steps" in item and ("basis" not in item or assessment not in ("met", "partial")):
            raise ValueError(f"{key}: steps require basis and a met or partial judgment")
        if "basis" in item and ("steps" in item or "requires" in item["basis"]):
            if document is None:
                document = Document(tuple(b.text for b in manuscript.blocks))
            located = check_moves(item, key, row, positions, document, result["review"])
            if not located and state == "met":
                state = "unknown"
        row["status"] = state
        criteria[key] = row
        if state not in ("met", "not_applicable"):
            result["review"].append({"code": "criterion_" + state, "check": key,
                                     "action_recorded": "action" in item})
    result["criteria"] = criteria


def apply(manuscript, plan, result):
    fields(plan, ("sections", "words", "criteria", "cross_references"), "Requirements")
    if not plan:
        raise ValueError("Empty requirements")
    check_sections(manuscript, plan, result)
    word_count(manuscript, plan.get("words", {}), result)
    check_criteria(manuscript, plan, result)
    if "cross_references" in plan:
        fields(plan["cross_references"], ("exclude_sections",), "Cross references")
    elif not (result["sections"] or result["criteria"] or plan.get("words")):
        raise ValueError("Empty requirements")
