"""Local citation style profiles and checks before formatting a bibliography."""

from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from xml.etree import ElementTree as ET

import doidata
import sjekk_referanser as references
import stildata
from forskningsdata import entries, record

DIRECTORY = Path(__file__).resolve().parents[1] / "assets/csl"
CSL = "{http://purl.org/net/xbiblio/csl}"


@dataclass(frozen=True)
class Style:
    name: str
    slug: str
    family: str

    @property
    def file(self):
        return DIRECTORY / (self.slug + ".csl")


STYLES = {
    "apa7": Style("APA 7", "apa", "author-date"),
    "harvard": Style("Cite Them Right Harvard", "harvard-cite-them-right", "author-date"),
    "ieee": Style("IEEE", "ieee", "numeric"),
    "vancouver": Style("NLM/Vancouver (citation-sequence)", "nlm-citation-sequence", "numeric"),
}


def profile(key):
    if key not in STYLES:
        raise ValueError("Choose one of " + ", ".join(STYLES))
    style = STYLES[key]
    try:
        root = ET.parse(style.file).getroot()
    except ET.ParseError as exc:
        raise ValueError("Could not parse the bundled CSL file") from exc
    info = root.find(CSL + "info")
    if (info is None or info.findtext(CSL + "id") != "http://www.zotero.org/styles/" + style.slug
            or info.find(f"{CSL}category[@citation-format='{style.family}']") is None
            or root.find(CSL + "citation") is None or root.find(CSL + "bibliography") is None
            or info.find(f"{CSL}link[@rel='independent-parent']") is not None):
        raise ValueError("Missing or mismatched independent CSL style")
    return {"key": key, "name": style.name, "family": style.family, "file": style.file.name,
            "source": "https://citationstyles.org/", "license": "CC BY-SA 3.0"}


def contributors(item, role):
    people = entries(item, role, "CSL")
    for person in people:
        record(person, "CSL name")
    return people


def check_common(item):
    """Name fields that need a reader, without printing names, titles or abstracts."""
    issues = []
    kind = doidata.string(item.get("type"))
    if not kind:
        issues.append("check_type")
    if not doidata.string(item.get("title")):
        issues.append("check_title")
    authors = contributors(item, "author")
    editors = contributors(item, "editor")
    if not authors and not (kind == "book" and editors):
        issues.append("check_authorship")
    for role, people in (("author", authors), ("editor", editors)):
        for n, person in enumerate(people, 1):
            literal = doidata.string(person.get("literal"))
            family = doidata.string(person.get("family"))
            if not (family or literal) or (literal and (family or doidata.string(person.get("given")))):
                issues.append(f"check_{role}_{n}")
    if not stildata.date_parts(item.get("issued")):
        issues.append("check_publication_date")
    for event, issue in (("accessed", "check_access_date"), ("original-date", "check_original_date"),
                         ("event-date", "check_event_date")):
        if event in item and not stildata.date_parts(item[event]):
            issues.append(issue)
    issued = item.get("issued")
    if isinstance(issued, dict) and (issued.get("circa") or issued.get("season")):
        issues.append("check_date_qualifier")
    if "DOI" in item and not stildata.bare_doi(item["DOI"]):
        issues.append("doi_omitted_from_preview")
    if "URL" in item and not stildata.web_link(item["URL"]):
        issues.append("url_omitted_from_preview")
    return issues


def available(item, field):
    value = item.get(field)
    return type(value) is int or bool(doidata.string(value))


def publication_fields(item, key):
    """Request verification rather than filling absent or inapplicable fields."""
    kind = doidata.string(item.get("type"))
    issues = []
    if kind in ("article-journal", "chapter", "paper-conference"):
        if not available(item, "container-title"):
            issues.append("check_container_title")
        if not any(available(item, field) for field in ("page", "number", "article-number")):
            issues.append("check_pages_or_article_number")
    if kind == "article-journal":
        if not available(item, "volume"):
            issues.append("check_volume_or_early_release")
        if key in ("ieee", "vancouver") and not available(item, "container-title-short"):
            issues.append("check_journal_abbreviation")
    if kind in ("book", "chapter", "report", "thesis", "dataset"):
        if not available(item, "publisher"):
            issues.append("check_publisher_or_institution")
        if kind in ("book", "chapter") and key != "apa7" and not available(item, "publisher-place"):
            issues.append("check_publisher_place")
    if kind == "chapter" and not item.get("editor"):
        issues.append("check_book_editors")
    if kind in ("webpage", "post-weblog"):
        if not available(item, "URL"):
            issues.append("check_web_address")
        if key != "apa7" and "accessed" not in item:
            issues.append("check_access_date")
    if kind and kind not in ("article-journal", "book", "chapter", "paper-conference", "report", "thesis",
                             "dataset", "webpage", "post-weblog"):
        issues.append("manual_source_type")
    return issues


def sequence(items, document):
    """Without a document use a labelled illustration, never infer first citation order."""
    if document is not None:
        yield from references.placed_groups(document)
    else:
        for n, item in enumerate(items, 1):
            yield f"entry {n}", [{"citationId": str(item["id"])}]


def citation_map(items, document, style, *, resolved=True):
    order = {}
    groups = []
    for location, group in sequence(items, document):
        ids = [str(cite["citationId"]) for cite in group]
        row = {"location": location, "ids": ids}
        for key in ids:
            order.setdefault(key, len(order) + 1)
        if resolved and style.family == "numeric":
            row["numbers"] = [order[key] for key in ids]
        groups.append(row)
    basis = "document" if document is not None else "example_list_order"
    return {"basis": basis if resolved else "unresolved",
            "first_use": list(order), "groups": groups}


def possible_collisions(items, key):
    """Spot shared display names. Citation processors decide whether a suffix is needed."""
    if STYLES[key].family != "author-date":
        return []
    groups = defaultdict(list)
    threshold = 3 if key == "apa7" else 4
    for position, item in enumerate(items, 1):
        dates = stildata.date_parts(item.get("issued"))
        issued = dates[0][0] if dates else None
        byline = item.get("author") or item.get("editor") or []
        names = tuple(doidata.folded(a.literal or a.family) for a in doidata.names(byline))
        if issued and names and all(names):
            displayed = names if len(names) < threshold else (names[0], None)
            groups[issued, displayed].append(position)
    return [indices for indices in groups.values() if len(indices) > 1]


def inspect(items, key, document=None):
    """Extend the ordinary reference audit only when a style is requested."""
    report = references.audit(items, document)
    report["style"] = profile(key)
    resolved = report["unique_ids"] == len(items) and not report.get("missing")
    report["sequence"] = citation_map(items, document, STYLES[key], resolved=resolved)
    checks = []
    for n, item in enumerate(items, 1):
        issues = check_common(item) + publication_fields(item, key)
        checks.append({"entry": n, "id": str(item["id"]), "issues": issues})
        report["review"].extend(f"Reference {n}: {issue}" for issue in issues)
    report["style_checks"] = checks
    report["similar_citations"] = possible_collisions(items, key)
    return report
