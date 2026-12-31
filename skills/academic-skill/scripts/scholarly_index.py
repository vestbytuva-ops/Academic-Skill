"""Build bounded queries for two public scholarly indexes. Inputs are never URLs."""
import re
from urllib.parse import urlencode

from doidata import crossref_notices
from doioppslag import lookup_allowed
from forskningsdata import KEY, record, text
from sjekk_referanser import doi_key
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

VERSION_FIELDS = {"is-preprint-of", "has-preprint", "is-version-of", "has-version",
                  "is-identical-to", "is-manuscript-of", "has-manuscript"}


def doi_value(value):
    key = doi_key(value)
    return key if key and len(key) <= 512 and lookup_allowed(key) else None


def candidate(raw, provider):
    """Keep minimal public lead metadata. Abstracts and full-text links are not evidence."""
    row = record(raw, "Index result")
    output = {"relations": []}
    key = doi_value(row.get("DOI" if provider == "crossref" else "doi"))
    if key:
        output["doi"] = key
    title = row.get("title")
    if provider == "crossref":
        title = title[0] if isinstance(title, list) and title else None
        for kind, entries in record(row.get("relation", {}), "Relations").items():
            if kind not in VERSION_FIELDS or not isinstance(entries, list):
                continue
            for entry in entries:
                if not isinstance(entry, dict) or str(entry.get("id-type", "")).lower() != "doi":
                    continue
                related = doi_value(entry.get("id"))
                if related and related != key:
                    output["relations"].append({"kind": kind, "doi": related})
        for change in crossref_notices(row):
            output["relations"].append({"kind": change["kind"], "direction": change["relation"],
                                        "doi": doi_value(change["doi"])})
    else:
        source, number = row.get("source"), str(row.get("id", ""))
        if (isinstance(source, str) and re.fullmatch("[A-Z]{2,8}", source)
                and re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,79}", number)):
            output["europepmc"] = f"{source}:{number}"
    if not key and "europepmc" not in output:
        return None
    if isinstance(title, str):
        title = " ".join(title.split())
        if 0 < len(title) <= 1000 and title.isprintable():
            output["title"] = title
    return output


def parse_page(plan, payload):
    data = record(payload, "Index response")
    cursor = None
    if plan["provider"] == "crossref":
        if data.get("status") != "ok":
            raise ValueError("Unsuccessful Crossref response")
        body = record(data.get("message"), "Crossref message")
        hits, rows = body.get("total-results"), body.get("items")
    else:
        hits = data.get("hitCount")
        name = {"forward": "citation", "backward": "reference"}.get(plan["purpose"], "result")
        listing = record(data.get(name + "List", {}), "Europe PMC list")
        rows = listing.get(name, [] if hits == 0 else None)
        if name == "result":
            cursor = data.get("nextCursorMark")
            if cursor is not None and (not isinstance(cursor, str) or len(cursor) > 4096 or not cursor.isprintable()):
                raise ValueError("Invalid response cursor")
    if (type(hits) is not int or hits < 0 or not isinstance(rows, list)
            or len(rows) > min(hits, plan["page_size"])):
        raise ValueError("Unexpected count or response shape")
    records = [candidate(row, plan["provider"]) for row in rows]
    return {"hits": hits, "returned": len(rows), "records": [r for r in records if r is not None]}, cursor
