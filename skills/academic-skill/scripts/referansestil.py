"""Local citation style profiles and checks before formatting a bibliography."""

from dataclasses import dataclass
from pathlib import Path
from xml.etree import ElementTree as ET

import doidata
import sjekk_referanser as references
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
    if doidata.first_year(item.get("issued")) is None:
        issues.append("check_publication_date")
    return issues


def inspect(items, key, document=None):
    """Extend the ordinary reference audit only when a style is requested."""
    report = references.audit(items, document)
    report["style"] = profile(key)
    checks = []
    for n, item in enumerate(items, 1):
        issues = check_common(item)
        checks.append({"entry": n, "id": str(item["id"]), "issues": issues})
        report["review"].extend(f"Reference {n}: {issue}" for issue in issues)
    report["style_checks"] = checks
    return report
