"""Build bounded queries for two public scholarly indexes. Inputs are never URLs."""
import re
from urllib.parse import urlencode

from forskningsdata import KEY, record, text
from sokeplan import date_field
from sokespor import identifiers

CROSSREF = "https://api.crossref.org/works"
EPMC = "https://www.ebi.ac.uk/europepmc/webservices/rest/"
PLATFORMS = {"crossref": "Crossref REST", "europepmc": "Europe PMC REST"}
EDGES = {"forward": "citations", "backward": "references"}
FIELDS = "DOI,title,published,type,relation,update-to"
MAX_PAGES, MAX_SIZE = 4, 20


def public_query(value):
    """Catch obvious accidental disclosure. A person still has to approve the terms."""
    if (not isinstance(value, str) or not 1 <= len(value) <= 320 or not value.strip()
            or not value.isprintable() or "\\" in value or "@" in value
            or re.search(r"(?i)://|www\.|(?:^|\s)/(?:home|Users|mnt)/|\b(?:password|token|api[_-]?key)\s*[:=]"
                         r"|(?:^|\s)\d{9,}(?:\s|$)", value)):
        raise ValueError("Use short public search terms without personal data, links, credentials or paths")
    return value.strip()


def prepare(raw):
    raw = record(raw, "Public request")
    allowed = {"id", "provider", "purpose", "query", "field", "from", "until", "page_size", "pages",
               "seed", "record", "targets", "round"}
    if raw.keys() - allowed:
        raise ValueError("Unexpected request fields. Keep the ledger and public terms separate")
    key = text(raw, "id", "Public request")
    index = text(raw, "provider", key)
    purpose = raw.get("purpose", "discover")
    if not KEY.fullmatch(key) or index not in PLATFORMS or purpose not in ("discover", "challenge", *EDGES):
        raise ValueError("Check the ID, index and purpose")
    requested = {"id": key, "provider": index, "purpose": purpose,
                 "targets": identifiers(raw, "targets", key)}
    for name, maximum, default in (("pages", MAX_PAGES, 1), ("page_size", MAX_SIZE, 5), ("round", 1000000, 1)):
        number = raw.get(name, default)
        if type(number) is not int or not 1 <= number <= maximum:
            raise ValueError(f"{name} must be between 1 and {maximum}")
        requested[name] = number
    if purpose in EDGES:
        if index != "europepmc" or {"query", "field", "from", "until"} & raw.keys():
            raise ValueError("Use Europe PMC and only the explicit seed and MED record for citation links")
        seed = text(raw, "seed", key)
        entry = text(raw, "record", key)
        if not KEY.fullmatch(seed) or not re.fullmatch(r"MED:[1-9][0-9]{0,8}", entry):
            raise ValueError("Supply a ledger seed ID and a public MED:PMID record")
        return dict(requested, seed=seed, record=entry)
    if {"seed", "record"} & raw.keys():
        raise ValueError("Seed IDs are reserved for forward or backward searches")
    requested["query"] = public_query(raw.get("query"))
    if index == "crossref":
        field = raw.get("field", "bibliographic")
        if field not in ("title", "bibliographic"):
            raise ValueError("Choose title or bibliographic")
        requested["field"] = field
    elif "field" in raw:
        raise ValueError("Use Europe PMC field syntax inside query")
    if "from" in raw or "until" in raw:
        for name in ("from", "until"):
            requested[name] = date_field(raw, name, key)
        if requested["from"] > requested["until"]:
            raise ValueError("Date bounds are reversed")
    return requested


def query(plan):
    if plan["purpose"] in EDGES:
        return plan["record"] + " " + EDGES[plan["purpose"]]
    value = plan["query"]
    if plan["provider"] == "europepmc" and "from" in plan:
        value = f"({value}) AND FIRST_PDATE:[{plan['from']} TO {plan['until']}]"
    return value


def endpoint(plan, page=1, cursor="*"):
    """Construct each URL from fixed hosts, including subsequent pages."""
    plan = prepare(plan)
    if type(page) is not int or not 1 <= page <= plan["pages"]:
        raise ValueError("Page outside this request")
    size = plan["page_size"]
    if plan["provider"] == "crossref":
        # The bounded window uses relevance ranking and shallow offsets.
        params = {"query." + plan["field"]: query(plan), "rows": size, "offset": (page - 1) * size,
                  "sort": "score", "order": "desc", "select": FIELDS}
        if "from" in plan:
            params["filter"] = f"from-pub-date:{plan['from']},until-pub-date:{plan['until']}"
        return CROSSREF + "?" + urlencode(params)
    if plan["purpose"] in EDGES:
        path = "MED/" + plan["record"][4:] + "/" + EDGES[plan["purpose"]]
        return EPMC + path + "?" + urlencode({"format": "json", "page": page, "pageSize": size})
    if not isinstance(cursor, str) or not 1 <= len(cursor) <= 4096 or not cursor.isprintable():
        raise ValueError("Invalid Europe PMC cursor")
    return EPMC + "search?" + urlencode({"query": query(plan), "format": "json", "resultType": "lite",
                                          "pageSize": size, "cursorMark": cursor})
