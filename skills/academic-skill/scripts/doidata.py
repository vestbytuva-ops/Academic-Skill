"""Read bibliographic records, keeping evidence from each provider separate."""

import html
import re
import unicodedata
from dataclasses import dataclass
from itertools import zip_longest

from forskningsdata import entries, record
from sjekk_referanser import doi_key


@dataclass(frozen=True)
class Author:
    family: str = ""
    given: str = ""
    literal: str = ""


@dataclass(frozen=True)
class Work:
    doi: str
    title: str
    years: tuple[int, ...]
    authors: tuple[Author, ...]
    notices: tuple[dict, ...] = ()
    truncated: bool = False


def string(value):
    return value.strip() if isinstance(value, str) else ""


def year(value):
    if type(value) is int and 1000 <= value <= 9999:
        return value
    if isinstance(value, str) and len(value) == 4 and value.isascii() and value.isdecimal():
        return year(int(value))
    return None


def first_year(date):
    """Dates can be partial. Never substitute an indexing or deposit year."""
    parts = date.get("date-parts") if isinstance(date, dict) else None
    if isinstance(parts, list) and parts and isinstance(parts[0], list) and parts[0]:
        return year(parts[0][0])
    return None


def names(items):
    for item in items:
        data = record(item, "Author")
        parts = [string(data.get(k)) for k in ("non-dropping-particle", "family")]
        yield Author(" ".join(filter(None, parts)), string(data.get("given")),
                     string(data.get("literal")) or string(data.get("name")))


def required_doi(raw):
    doi = doi_key(raw)
    if not doi:
        raise ValueError("Registry work needs a valid DOI")
    return doi


def crossref_notices(data):
    """A work with update-to is the *notice*, not the paper being updated."""
    events = {}
    for field, relation in (("updated-by", "updated_by"), ("update-to", "updates")):
        for raw in entries(data, field, "Crossref"):
            change = record(raw, f"Crossref {field}")
            kind = string(change.get("type")).lower()
            if not re.fullmatch(r"[a-z-]{1,64}", kind):
                kind = "unspecified"
            doi = doi_key(change.get("DOI"))
            sources = events.setdefault((relation, kind, doi), set())
            source = string(change.get("source"))
            if source in ("publisher", "retraction-watch"):
                sources.add(source)
    for (relation, kind, doi), sources in events.items():
        yield {"relation": relation, "kind": kind, "doi": doi, "sources": sorted(sources)}


def openalex_notices(data):
    for field in ("is_retracted", "is_pulled"):
        if field not in data:
            continue
        if type(data[field]) is not bool:
            raise ValueError(f"OpenAlex: expected a boolean for {field}")
        if data[field]:
            yield {"relation": "flag", "kind": field}
    if "is_retracted" not in data:
        yield {"relation": "unknown", "kind": "no_retraction_field"}
    for raw in entries(data, "pull_notice_works", "OpenAlex"):
        notice = record(raw, "OpenAlex pull notice")
        kind = string(notice.get("link_type"))
        if kind not in ("retraction", "withdrawal", "removal"):
            kind = "unspecified"
        identifier = string(notice.get("id"))
        link = identifier if re.fullmatch(r"https://openalex\.org/W[0-9]+", identifier) else None
        yield {"relation": "linked_notice", "kind": kind, "id": link}


def crossref(raw):
    """Read one Crossref REST response or one item from a work list."""
    data = record(raw, "Crossref")
    if "message" in data:
        if data.get("status") != "ok" or data.get("message-type") != "work":
            raise ValueError("Expected a successful Crossref work response")
        data = record(data["message"], "Crossref work")
    key = required_doi(data.get("DOI"))
    titles = entries(data, "title", "Crossref")
    title = string(titles[0]) if titles else ""
    fields = ("published-print", "published-online", "published", "issued")
    years = {first_year(data.get(field)) for field in fields}
    authors = tuple(names(entries(data, "author", "Crossref")))
    return Work(key, title, tuple(sorted(years - {None})), authors, tuple(crossref_notices(data)))


def openalex(raw):
    """Use the byline spelling when present, with display names as a fallback."""
    data = record(raw, "OpenAlex")
    key = required_doi(data.get("doi"))
    title = string(data.get("title")) or string(data.get("display_name"))
    published = year(data.get("publication_year"))
    authors = []
    for raw_author in entries(data, "authorships", "OpenAlex"):
        author = record(raw_author, "OpenAlex authorship")
        credited = string(author.get("raw_author_name"))
        if not credited and author.get("author") is not None:
            credited = string(record(author["author"], "OpenAlex author").get("display_name"))
        authors.append(Author(literal=credited))
    truncated = data.get("is_authors_truncated", False)
    if type(truncated) is not bool:
        raise ValueError("OpenAlex: expected is_authors_truncated to be true or false")
    count = data.get("authors_count")
    truncated = truncated or (type(count) is int and count > len(authors))
    return Work(key, title, (published,) if published else (), tuple(authors),
                tuple(openalex_notices(data)), truncated=truncated)


def folded(text):
    return " ".join(unicodedata.normalize("NFC", text).casefold().split())


def title_key(value):
    """Ignore presentation differences, retaining significant punctuation and digits."""
    plain = re.sub(r"</?(?:i|b|em|strong|jats:italic|jats:bold)>", "", value, flags=re.I)
    return folded(html.unescape(plain)).removesuffix(".")


def field_status(local, remote, same):
    if not local and not remote:
        return "missing_both"
    if not local:
        return "missing_local"
    if not remote:
        return "missing_registry"
    return "match" if same else "different"


def given_names(value):
    return re.findall(r"[^\W\d_]+", folded(value))


def compare_author(local, other):
    """Compare bylines conservatively. None means the available names are incomplete."""
    if local.literal:
        name = other.literal or " ".join((other.given, other.family)).strip()
        return folded(local.literal) == folded(name) if name else None
    if not local.family:
        return None
    family = folded(local.family)
    if other.family:
        if family != folded(other.family):
            return False
        given = other.given
    elif other.literal:
        # Use the supplied family name to locate the boundary. Never infer it
        # by splitting a multi-word OpenAlex byline at the last space.
        raw = folded(other.literal)
        if raw == family:
            given = ""
        elif raw.endswith(" " + family):
            given = raw[:-(len(family) + 1)]
        elif raw.startswith(family + ","):
            given = raw[len(family) + 1:]
        else:
            return False
    else:
        return None
    first = given_names(local.given)
    second = given_names(given)
    for left, right in zip(first, second, strict=False):
        if left[0] != right[0] or (min(len(left), len(right)) > 1 and left != right):
            return False
    return True if len(first) == len(second) else None


def compare_authors(local, work):
    if work.truncated:
        return "incomplete", []
    if not local or not work.authors:
        return field_status(local, work.authors, False), []
    matches = [compare_author(a, b) if a and b else False for a, b in zip_longest(local, work.authors)]
    positions = [i for i, same in enumerate(matches, 1) if not same]
    if len(local) != len(work.authors) or False in matches:
        return "different", positions
    return ("incomplete" if positions else "match"), positions


def compare(entry, work):
    """Report individual comparisons rather than a combined confidence score."""
    if required_doi(entry.get("DOI")) != work.doi:
        raise ValueError("Registry returned another DOI")
    title = title_key(string(entry.get("title")))
    registered = title_key(work.title)
    issued = first_year(entry.get("issued"))
    authors = tuple(names(entries(entry, "author", "CSL")))
    status, positions = compare_authors(authors, work)
    fields = {
        "title": field_status(title, registered, title == registered),
        "year": field_status(issued, work.years, issued in work.years),
        "authors": status,
    }
    result = {"fields": fields, "registry_years": list(work.years), "notices": list(work.notices),
              "local_author_count": len(authors), "registry_author_count": len(work.authors),
              "author_review_positions": positions}
    if fields["title"] in ("different", "missing_local"):
        # Give the reader the conflicting registry value without reproducing
        # the local manuscript, author names or an entire service response.
        displayed = " ".join(work.title.split())
        result["registry_title"] = displayed[:512]
        if len(displayed) > 512:
            result["registry_title_truncated"] = True
    return result


PROVIDERS = {"crossref": crossref, "openalex": openalex}


def index_records(provider, documents):
    """Index explicit snapshots. A duplicate record must not overwrite a prior revision."""
    parse = PROVIDERS[provider]
    records = {}
    for raw in documents:
        batch = raw if isinstance(raw, list) else [raw]
        for item in batch:
            work = parse(item)
            if work.doi in records:
                raise ValueError(f"Repeated DOI in {provider} snapshots. Choose one version per DOI.")
            records[work.doi] = work
    return records
