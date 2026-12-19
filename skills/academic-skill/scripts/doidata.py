"""Read bibliographic records, keeping evidence from each provider separate."""

from dataclasses import dataclass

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
        yield Author(string(data.get("family")), string(data.get("given")),
                     string(data.get("literal")) or string(data.get("name")))


def required_doi(raw):
    doi = doi_key(raw)
    if not doi:
        raise ValueError("Registry work needs a valid DOI")
    return doi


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
    return Work(key, title, tuple(sorted(years - {None})), authors)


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
    return Work(key, title, (published,) if published else (), tuple(authors), truncated=truncated)
