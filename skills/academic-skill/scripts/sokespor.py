"""Audit optional search history and shared origins in a research ledger, offline."""

from collections import defaultdict
from urllib.parse import urlsplit

from forskningsdata import KEY, entries, record, text, unique_id
from rens_kildelenker import clean_url
from sjekk_referanser import doi_key
from sokeplan import date_field

DIMENSIONS = ("population", "contrast", "outcome", "follow_up", "unit")


def identifiers(row, field, where):
    values = entries(row, field, where)
    if any(not isinstance(value, str) or not KEY.fullmatch(value) for value in values):
        raise ValueError(f"{where}.{field}: expected IDs")
    if len(set(values)) != len(values):
        raise ValueError(f"{where}.{field}: duplicate IDs")
    return values


def compare_basis(claim, key, review):
    """Compare user-coded dimensions only. Keep the labels and the evidence private."""
    evidence = claim.get("evidence", [])
    if not any("basis" in item for item in evidence):
        return {}
    by_dimension = defaultdict(lambda: defaultdict(list))
    for index, item in enumerate(evidence, 1):
        where = f"{key} evidence {index}"
        basis = record(item.get("basis", {}), where)
        if basis.keys() - set(DIMENSIONS) or ("basis" in item and not basis):
            raise ValueError(f"{where}: use one or more known comparison dimensions")
        for dimension in basis:
            label = text(basis, dimension, where)
            by_dimension[dimension][label].append(index)
    differences, gaps = {}, {}
    for dimension, groups in by_dimension.items():
        if len(groups) > 1:
            differences[dimension] = list(groups.values())
            review.append(f"{key}: evidence differs on {dimension}")
        missing = [i for i, entry in enumerate(evidence, 1) if dimension not in entry.get("basis", {})]
        if missing:
            gaps[dimension] = missing
            review.append(f"{key}: incomplete {dimension} comparison")
    return {"different_basis": differences, "missing_basis": gaps}


def indexed_coverage(row, key):
    """Count returned records separately from shortlisted sources and human screening."""
    detail = record(row["retrieval"], key)
    pages = entries(detail, "pages", key)
    if not pages or type(detail.get("replay")) is not bool:
        raise ValueError(f"{key}: missing retrieval pages or replay flag")
    total = 0
    for n, item in enumerate(pages, 1):
        record(item, key)
        if (item.get("page") != n or type(item.get("returned")) is not int or type(item.get("hits")) is not int
                or not 0 <= item["returned"] <= item["hits"]):
            raise ValueError(f"{key}: inconsistent page coverage")
        total += item["returned"]
    conflicts = entries(detail, "conflicts", key)
    if any(type(n) is not int or n < 1 or n > total for n in conflicts) or len(set(conflicts)) != len(conflicts):
        raise ValueError(f"{key}: invalid identifier conflicts")
    for label in ("unidentified", "repeated", "returned"):
        if type(detail.get(label)) is not int or detail[label] < 0:
            raise ValueError(f"{key}: missing retrieval count")
    if (total != detail["returned"] or row.get("hits", detail.get("reported_hits")) != pages[0]["hits"]
            or total != detail["repeated"] + detail["unidentified"] + len(conflicts) + len(row["found"])):
        raise ValueError(f"{key}: reconcile returned records with unique leads, repeats and unresolved IDs")
    stop = text(detail, "stop", key)
    if stop == "reported_total" and (total != pages[0]["hits"] or any(p["hits"] != total for p in pages)):
        raise ValueError(f"{key}: incomplete retrieval labelled as complete")
    if (stop == "blocked") != ("failure" in detail):
        raise ValueError(f"{key}: missing or inconsistent failed page")
    return {"pages": len(pages), "returned": total, "leads": len(row["found"]), "stop": stop,
            "replay": detail["replay"], "unmatched": detail["unidentified"] + len(conflicts)}


def audit(log):
    """Called after the ledger has checked source, claim and evidence references."""
    review = []
    origins = {}
    roles = {}
    locators = defaultdict(list)
    dois = defaultdict(list)
    first_seen = {}
    shared = defaultdict(list)
    for source in log.get("sources", []):
        key = source["id"].strip()
        origins[key] = identifiers(source, "origins", key)
        for origin in origins[key]:
            shared[origin].append(key)
        if type(source.get("partial_origins", False)) is not bool:
            raise ValueError(f"{key}.partial_origins must be true or false")
        if source.get("partial_origins"):
            review.append(f"{key}: only some origins are documented")
        roles[key] = text(source, "role", key)
        if roles[key] not in {"primary", "secondary", "synthesis", "lead"}:
            raise ValueError(f"{key}: unknown source role")
        if type(source.get("supplied", False)) is not bool:
            raise ValueError(f"{key}.supplied must be true or false")
        if source.get("supplied"):
            first_seen[key] = ""
        locator = source["locator"].strip()
        doi = doi_key(source.get("doi", locator))
        if doi:
            dois[doi].append(key)
        elif "doi" in source:
            review.append(f"{key}: check DOI format")
        clean = clean_url(locator)
        if clean != locator:
            review.append(f"{key}: clean the referral parameter in the locator")
        if clean.lower().startswith(("http://", "https://")):
            address = urlsplit(clean)
            if (not address.hostname or address.username is not None or address.port == 0
                    or "\\" in clean or any(c.isspace() or ord(c) < 32 for c in clean)):
                raise ValueError(f"{key}: use a direct source URL without credentials")
            locators[address._replace(netloc=address.netloc.lower(), fragment="").geturl()].append(key)
    for groups, label in ((locators, "URL before fragment"), (dois, "DOI")):
        for keys in groups.values():
            if len(keys) > 1:
                review.append(f"{', '.join(keys)}: same {label}, check shared origin")

    by_status = {"planned": [], "blocked": [], "run": []}
    routes = defaultdict(list)
    coverage = {}
    seen = set()
    for raw in entries(log, "searches", "Ledger"):
        row = record(raw, "Search")
        key = unique_id(row, seen, "Search")
        seen.add(key)
        for field in ("platform", "query"):
            text(row, field, key)
        purpose = text(row, "purpose", key)
        status = text(row, "status", key)
        if status not in by_status:
            raise ValueError(f"{key}: expected planned, blocked or run")
        by_status[status].append(key)
        seed = None
        if purpose in ("forward", "backward") or "seed" in row:
            seed = text(row, "seed", key)
            if seed not in first_seen:
                raise ValueError(f"{key}: identify a supplied or previously found seed")
        if status != "run" and {"hits", "found", "screened"} & row.keys():
            raise ValueError(f"{key}: only executed searches can record results")
        if status == "planned":
            if "date" in row:
                raise ValueError(f"{key}: a plan has no execution date")
            continue
        date = date_field(row, "date", key)
        if seed and date < first_seen[seed]:
            raise ValueError(f"{key}: search predates its seed")
        if status == "blocked":
            text(row, "reason", key)
            review.append(f"{key}: search blocked")
            continue
        text(row, "scope", key)
        text(row, "filters", key)
        if "found" not in row:
            raise ValueError(f"{key}: record found IDs or an empty list")
        found = identifiers(row, "found", key)
        for field in ("screened", "hits"):
            if field in row and (type(row[field]) is not int or row[field] < len(found)):
                raise ValueError(f"{key}: {field} must cover all recorded results")
        if "hits" in row and row.get("screened", 0) > row["hits"]:
            raise ValueError(f"{key}: screened exceeds hits")
        if "retrieval" in row:
            coverage[key] = indexed_coverage(row, key)
            if coverage[key]["stop"] != "reported_total":
                review.append(f"{key}: limited index coverage")
            if coverage[key]["unmatched"]:
                review.append(f"{key}: reconcile unresolved record identities")
        for source in found:
            if source not in origins:
                raise ValueError(f"{key}: unknown source ID in found")
            first_seen[source] = min(first_seen.get(source, date), date)
            routes[source].append(key)
    if not by_status["run"]:
        review.append("No executed searches recorded")
    for source in sorted(origins.keys() - first_seen.keys()):
        review.append(f"{source}: no discovery route or supplied source recorded")

    claims = []
    for claim in log.get("claims", []):
        key = claim["id"].strip()
        groups = defaultdict(list)
        support = set()
        for evidence in claim.get("evidence", []):
            source = evidence["source"].strip()
            if evidence["assessment"].strip() != "supports" or source in support:
                continue
            support.add(source)
            if not origins[source]:
                review.append(f"{key}: {source} has unknown origin")
            for origin in origins[source]:
                groups[origin].append(source)
            if roles[source] == "lead":
                review.append(f"{key}: {source} is only a lead")
        for origin, members in groups.items():
            if len(members) > 1:
                review.append(f"{key}: {', '.join(members)} share origin {origin}")
        if support and not any(roles[s] in {"primary", "synthesis"} for s in support):
            review.append(f"{key}: follow the secondary material to its source")
        claims.append({"claim": key, "reported_support_by_origin": dict(groups),
                       **compare_basis(claim, key, review)})
    overlaps = {origin: ids for origin, ids in shared.items() if len(ids) > 1}
    result = {"status": by_status, "found_by": dict(routes), "known_overlap": overlaps, "claims": claims}
    if coverage:
        result["indexed_coverage"] = coverage
    return result, review
