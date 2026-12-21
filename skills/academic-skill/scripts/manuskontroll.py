"""Review visible manuscript text without exposing excerpts or acting on its links."""

import re
from collections import defaultdict

MARKERS = {
    "draft_marker": re.compile(r"\b(?:TODO|FIXME|TBD|TK)\b|\[(?:sett inn|insert)\b[^]]*\]"),
    "missing_citation": re.compile(r"\[(?:kilde mangler|trenger kilde|kjelde manglar|citation needed|\?+)\]", re.I),
    "broken_field": re.compile(r"\b(?:error!\s*(?:reference source not found|bookmark not defined)"
                               r"|feil!\s*(?:fant ikke referansekilden|bokmerke er ikke definert))", re.I),
}


def review_text(manuscript):
    """Return one finding per marker type with one location per affected block."""
    findings = defaultdict(list)
    for block in manuscript.blocks:
        for code, pattern in MARKERS.items():
            if pattern.search(block.text):
                findings[code].append(block.location)
    return [{"code": code, "locations": locations} for code, locations in findings.items()]


LABEL = re.compile(
    r"\b(?P<kind>figur(?:e)?|fig\.|tabell|table)\s+(?P<number>[1-9]\d{0,4}(?:\.\d{1,4})*)"
    r"(?!\w|\.\d)", re.I,
)


def cross_references(manuscript, result, skipped=()):
    """Recognize numbered labels with explicit caption punctuation only."""
    targets = {}
    for index, block in enumerate(manuscript.blocks):
        if index in skipped:
            continue
        for match in LABEL.finditer(block.text):
            kind = "figure" if match["kind"].lower().startswith("fig") else "table"
            label = f"{kind} {match['number']}"
            data = targets.setdefault(label, {"captions": [], "mentions": []})
            at_start = not block.text[:match.start()].strip(" *_")
            rest = block.text[match.end():].lstrip("*_")
            caption = at_start and re.match(r"^(?:[.:](?!\d)|\s+[-–—]\s+)", rest)
            locations = data["captions" if caption else "mentions"]
            if not locations or locations[-1] != block.location:
                locations.append(block.location)
    for key, row in targets.items():
        if len(row["captions"]) > 1:
            result["review"].append({"code": "duplicate_caption", "check": key, "locations": row["captions"]})
        if not row["captions"]:
            result["review"].append({"code": "caption_unseen", "check": key, "locations": row["mentions"]})
        if not row["mentions"]:
            result["review"].append({"code": "mention_unseen", "check": key, "locations": row["captions"]})
    result["cross_references"] = targets


IDENTIFIERS = {
    "email": re.compile(r"(?<![\w.+-])[\w.+-]+@[\w.-]+\.[^\W\d_]{2,}", re.I),
    "orcid": re.compile(r"\b\d{4}-\d{4}-\d{4}-\d{3}[\dX]\b", re.I),
    "student_id": re.compile(r"\b(?:student(?:nummer|nr\.?|[- ]?id| number)|matrikkelnummer)\s*[:#=-]?\s*\w*\d{4,}\b", re.I),
}


def check_identity(manuscript, filename, result):
    """Surface locations only. An empty result is never a certificate of anonymity."""
    checks = ["visible_text", "filename_patterns"]
    if manuscript.format == "docx":
        checks.extend(("word_properties", "word_headers_footers_notes"))
    if manuscript.format == "pdf":
        checks.append("pdf_author")
    if manuscript.format == "md":
        checks.append("markdown_metadata")
        if manuscript.metadata_locations:
            result["review"].append({"code": "markdown_identity", "locations": list(manuscript.metadata_locations)})
    for code, pattern in IDENTIFIERS.items():
        locations = [b.location for b in manuscript.blocks if pattern.search(b.text)]
        locations.extend(where for kind, where in manuscript.identity_markers if kind == code)
        if pattern.search(filename):
            locations.append("filename")
        if locations:
            result["review"].append({"code": "possible_" + code, "locations": locations})
    result["review"].extend({"code": code} for code in manuscript.identity)
    result["anonymity"] = {"checked": checks, "manual_review_needed": True}
