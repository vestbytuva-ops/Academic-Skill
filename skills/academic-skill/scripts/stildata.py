"""Project explicit bibliographic fields into an isolated, local citeproc input."""

import re
from dataclasses import dataclass
from datetime import date
from urllib.parse import unquote, urlsplit

from doioppslag import lookup_allowed
from rens_kildelenker import clean_url
from sjekk_referanser import DOI_URL, doi_key

FIELDS = (
    "type", "title", "title-short", "container-title", "container-title-short", "collection-title",
    "collection-number", "volume", "issue", "edition", "page", "number", "publisher", "publisher-place",
    "event", "event-title", "event-place", "genre", "medium", "version", "language", "original-title",
    "original-publisher", "original-publisher-place", "archive", "archive-place", "archive_location",
    "ISBN", "ISSN", "status", "source",
)
NAME_FIELDS = ("given", "family", "suffix", "literal", "non-dropping-particle", "dropping-particle")


@dataclass(frozen=True)
class BibliographyLocale:
    heading: str
    alias: str | None = None


LOCALES = {
    "en-US": BibliographyLocale("References", "en"),
    "en-GB": BibliographyLocale("References"),
    "nb-NO": BibliographyLocale("Referanser", "nb"),
    "nn-NO": BibliographyLocale("Referansar", "nn"),
    "es-ES": BibliographyLocale("Referencias", "es"),
    "fr-FR": BibliographyLocale("Références", "fr"),
    "de-DE": BibliographyLocale("Literaturverzeichnis", "de"),
    "pt-BR": BibliographyLocale("Referências"),
    "pt-PT": BibliographyLocale("Referências"),
}
LANGUAGES = {key: tag for tag, locale in LOCALES.items() for key in (tag, locale.alias) if key}


def bare_doi(value):
    """Keep the printed DOI case while removing the resolver, query and fragment."""
    if not lookup_allowed(doi_key(value)):
        return None
    value = value.strip()
    if DOI_URL.match(value):
        return unquote(urlsplit(value).path[1:], errors="strict")
    return re.sub(r"^doi:\s*", "", value, flags=re.I)


def web_link(value):
    if (not isinstance(value, str) or not value.isprintable() or any(c.isspace() for c in value)
            or "\\" in value):
        return None
    try:
        parts = urlsplit(value)
        if (parts.scheme in ("http", "https") and parts.hostname and parts.username is None
                and parts.port != 0):
            return clean_url(value)
    except ValueError:
        return None
    return None


def date_parts(raw):
    """Allow partial dates and ranges without treating a deposit or access date as publication."""
    parts = raw.get("date-parts") if isinstance(raw, dict) else None
    if not isinstance(parts, list) or len(parts) not in (1, 2):
        return None
    checked = []
    for row in parts:
        if not isinstance(row, list) or not 1 <= len(row) <= 3:
            return None
        if any(type(v) not in (str, int) or not re.fullmatch("[0-9]{1,4}", str(v)) for v in row):
            return None
        numbers = [int(v) for v in row]
        try:
            date(*(numbers + [1] * (3 - len(numbers))))
        except ValueError:
            return None
        checked.append(numbers)
    if len(checked) == 2 and tuple(checked[0])[:len(checked[1])] > tuple(checked[1]):
        return None
    return checked


def bibliographic_item(item, key):
    """Leave notes, abstracts, attachments, local paths and custom fields behind."""
    data = {"id": key}
    for name in FIELDS:
        if type(item.get(name)) in (str, int):
            data[name] = item[name]
    if (item.get("type") == "article-journal" and not data.get("number")
            and type(item.get("article-number")) in (str, int)):
        data["number"] = item["article-number"]
    for name in ("DOI", "URL"):
        value = (bare_doi if name == "DOI" else web_link)(item.get(name))
        if value:
            data[name] = value
    for role in ("author", "editor", "translator", "collection-editor"):
        if role in item:
            people = item[role]
            if not isinstance(people, list) or not all(isinstance(person, dict) for person in people):
                raise ValueError(f"CSL: expected {role} objects")
            data[role] = [{k: p[k] for k in NAME_FIELDS if isinstance(p.get(k), str)} for p in people]
    for event in ("issued", "accessed", "original-date", "event-date"):
        parts = date_parts(item.get(event))
        if parts:
            data[event] = {"date-parts": parts}
    return data


def affix(nodes):
    """Allow text and simple emphasis in a locator but never copy arbitrary document blocks."""
    if not isinstance(nodes, list):
        raise ValueError("Malformed citation prefix or suffix")
    result = []
    for node in nodes:
        tag = node.get("t") if isinstance(node, dict) else None
        if tag == "Str" and isinstance(node.get("c"), str):
            result.append({"t": "Str", "c": node["c"]})
        elif tag in ("Space", "SoftBreak", "LineBreak"):
            result.append({"t": "Space"})
        elif tag in ("Emph", "Strong", "SmallCaps", "Superscript", "Subscript"):
            result.append({"t": tag, "c": affix(node.get("c"))})
        else:
            raise ValueError("Review complex citation prefixes or suffixes manually")
    return result


def citation_node(group, ids, number):
    citations = []
    for cite in group:
        mode = cite.get("citationMode", {"t": "NormalCitation"})
        if not isinstance(mode, dict) or mode.get("t") not in ("NormalCitation", "AuthorInText", "SuppressAuthor"):
            raise ValueError("Unknown citation mode")
        citations.append({
            "citationId": ids[str(cite["citationId"])],
            "citationPrefix": affix(cite.get("citationPrefix", [])),
            "citationSuffix": affix(cite.get("citationSuffix", [])),
            "citationMode": {"t": mode["t"]}, "citationNoteNum": number, "citationHash": 0,
        })
    return {"t": "Cite", "c": [citations, []]}


def prepare(items, document, report, language):
    """Create synthetic citation paragraphs with no document metadata, paths or filters."""
    from referansestil import sequence

    if report["sequence"]["basis"] == "unresolved" or not report["sequence"]["groups"]:
        raise ValueError("Resolve missing or duplicate keys and confirm citation coverage first")
    if language not in LOCALES:
        raise ValueError("Unknown bibliography language")
    cited = set(report["sequence"]["first_use"])
    selected = cited | set(report.get("nocite", []))
    index = {str(item["id"]): f"item{i}" for i, item in enumerate(items, 1)
             if "*" in selected or str(item["id"]) in selected}
    bibliography = [bibliographic_item(item, index[str(item["id"])]) for item in items if str(item["id"]) in index]
    meta = {"lang": {"t": "MetaString", "c": language}}
    uncited = [key for key in index if key not in cited]
    if uncited:
        node = citation_node([{"citationId": key} for key in uncited], index, 0)
        meta["nocite"] = {"t": "MetaInlines", "c": [node]}
    blocks = []
    for n, (_, group) in enumerate(sequence(items, document), 1):
        blocks.append({"t": "Para", "c": [citation_node(group, index, n)]})
    return {"meta": meta, "blocks": blocks}, bibliography, {value: key for key, value in index.items()}
