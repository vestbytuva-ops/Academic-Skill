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
