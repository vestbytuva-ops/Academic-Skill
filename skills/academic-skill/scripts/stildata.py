"""Project explicit bibliographic fields into an isolated, local citeproc input."""

import re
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


def bare_doi(value):
    """Keep the printed DOI case while removing the resolver, query and fragment."""
    if not lookup_allowed(doi_key(value)):
        return None
    value = value.strip()
    if DOI_URL.match(value):
        return unquote(urlsplit(value).path[1:], errors="strict")
    return re.sub(r"^doi:\s*", "", value, flags=re.I)


def web_link(value):
    if not isinstance(value, str) or not value.isprintable() or any(c.isspace() for c in value):
        return None
    try:
        parts = urlsplit(value)
        if parts.scheme in ("http", "https") and parts.hostname and parts.username is None:
            return clean_url(value)
    except ValueError:
        return None
    return None


def bibliographic_item(item, key):
    """Leave notes, abstracts, attachments, local paths and custom fields behind."""
    data = {"id": key}
    for name in FIELDS:
        if type(item.get(name)) in (str, int):
            data[name] = item[name]
    if item.get("type") == "article-journal" and not data.get("number"):
        if type(item.get("article-number")) in (str, int):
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
        raw = item.get(event)
        if isinstance(raw, dict) and isinstance(raw.get("date-parts"), list):
            parts = raw["date-parts"]
            if all(isinstance(row, list) and all(type(v) in (str, int) for v in row) for row in parts):
                data[event] = {"date-parts": parts}
    return data
