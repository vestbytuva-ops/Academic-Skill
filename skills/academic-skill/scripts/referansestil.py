"""Local citation style profiles and checks before formatting a bibliography."""

from dataclasses import dataclass
from pathlib import Path
from xml.etree import ElementTree as ET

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
