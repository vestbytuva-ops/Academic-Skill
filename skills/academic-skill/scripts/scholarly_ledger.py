"""Match stable identifiers without turning search leads into independent evidence."""
from collections import defaultdict
from copy import deepcopy
from urllib.parse import quote

from scholarly_index import EDGES, PLATFORMS, VERSION_FIELDS, doi_value, prepare, query
from sjekk_forskningslogg import report


def keys(row):
    doi = doi_value(row.get("doi", row.get("locator")))
    return {"doi:" + doi} if doi else set()


def identifiers(row):
    values = keys(row)
    if row.get("europepmc"):
        values.add("epmc:" + row["europepmc"])
    return values


def merge_candidates(sources, results, prefix, *, views=None):
    """Return a new list and the discovery route. Never collapse distinct DOIs by title."""
    rows = deepcopy(sources)
    by_id = {row["id"].strip(): row for row in rows}
    lookup = defaultdict(set)
    for key, row in by_id.items():
        for link in identifiers(row):
            lookup[link].add(key)
    found, conflicts = [], []
    for number, item in enumerate(results, 1):
        links = identifiers(item)
        if not links:
            raise ValueError("An index candidate must have a stable identifier")
        matched = set().union(*(lookup[link] for link in links))
        if len(matched) > 1:
            # One article can be cited as a replication and as a synthesis. Reference
            # the bibliographic hit once, and keep every scoped ledger view intact.
            dois = {doi_value(by_id[k].get("doi", by_id[k].get("locator"))) for k in matched}
            accessions = {by_id[k].get("europepmc") for k in matched} | {item.get("europepmc")}
            if (len(dois) != 1 or None in dois or len(accessions - {None}) > 1
                    or item.get("doi") and item["doi"] not in dois):
                conflicts.append(number)
                continue
            primary = min(matched)
            if views is not None:
                views[primary] = sorted(matched)
            matched = {primary}
        if matched:
            key = next(iter(matched))
            source = by_id[key]
            if (keys(source) and keys(item) and keys(source) != keys(item)
                    or source.get("europepmc") and item.get("europepmc")
                    and source["europepmc"] != item["europepmc"]):
                conflicts.append(number)
                continue
        else:
            key = f"{prefix}.{number}"
            while key in by_id:
                key += "_"
            if "doi" in item:
                locator = "https://doi.org/" + quote(item["doi"], safe="/:;()")
            else:
                locator = "https://europepmc.org/article/" + item["europepmc"].replace(":", "/")
            source = {"id": key, "title": item.get("title", "[Title unavailable]"),
                      "locator": locator, "role": "lead", "access": "metadata", "origins": []}
            rows.append(source)
            by_id[key] = source
        if key not in found:
            found.append(key)
        for field in ("doi", "europepmc"):
            if field in item:
                source.setdefault(field, item[field])
        if source["title"] == "[Title unavailable]" and item.get("title"):
            source["title"] = item["title"]
        for relation in item["relations"]:
            records = source.setdefault("index_relations", [])
            if relation not in records:
                records.append(deepcopy(relation))
        for link in links:
            lookup[link].add(key)
    return rows, found, conflicts


def version_groups(sources):
    """Connect explicit version links transitively without assigning study origins or findings."""
    neighbors = defaultdict(set)
    ids = defaultdict(list)
    for source in sources:
        doi = doi_value(source.get("doi", source.get("locator")))
        if not doi:
            continue
        ids[doi].append(source["id"])
        for link in source.get("index_relations", []):
            target = doi_value(link.get("doi"))
            if link.get("kind") in VERSION_FIELDS and target:
                neighbors[doi].add(target)
                neighbors[target].add(doi)
    groups, seen = [], set()
    for doi in sorted(neighbors):
        todo, group = [doi], []
        while todo:
            item = todo.pop()
            if item in seen:
                continue
            seen.add(item)
            group.extend(ids[item])
            todo.extend(neighbors[item] - seen)
        if len(group) > 1:
            groups.append(sorted(group))
    return sorted(groups)

def base_ledger(data, request):
    """Fail before any network access when the local ledger cannot accept this search."""
    plan = prepare(request)
    log = deepcopy(data)
    log.setdefault("searches", [])
    log.setdefault("sources", [])
    report(log)
    if set(plan["targets"]) - {claim["id"].strip() for claim in log.get("claims", [])}:
        raise ValueError("Unknown claim target")
    seen = {row["id"].strip() for row in log["sources"] if row.get("supplied")}
    for row in list(log["searches"]):
        if row["id"].strip() == plan["id"]:
            if row["status"] != "planned" or row.get("public_request") != plan:
                raise ValueError("Choose a new ID or execute the identical recorded plan")
            log["searches"].remove(row)
        if row["status"] == "run":
            seen.update(row["found"])
        if row["status"] != "planned" and row.get("round", 1) > plan["round"]:
            raise ValueError("Choose the current or a later search round")
    if plan["purpose"] in EDGES:
        seeds = [s for s in log["sources"] if s["id"].strip() == plan["seed"]]
        if plan["seed"] not in seen or not seeds or seeds[0].get("europepmc") != plan["record"]:
            raise ValueError("The seed must already be supplied or found with the same Europe PMC record")
    return log


def integrate(data, result, *, replay=False):
    plan = prepare(result["request"])
    log = base_ledger(data, plan)
    key = plan["id"]
    filters = []
    if "field" in plan:
        filters.append("query." + plan["field"])
    if "from" in plan:
        filters.append(plan["from"] + " to " + plan["until"])
    row = {name: plan[name] for name in ("id", "purpose", "targets", "round", "seed") if name in plan}
    row.update(platform=PLATFORMS[plan["provider"]], query=query(plan), filters=", ".join(filters) or "None",
               public_request=plan, status="planned")
    log["searches"].append(row)
    if result["stop"] != "planned":
        row["date"] = result["date"]
        if any(r.get("date", "") > row["date"] for r in log["searches"][:-1]):
            raise ValueError("This attempt predates a later search. Replay against an earlier ledger")
        pages = result["pages"]
        trace = {"stop": result["stop"], "replay": replay, "pages": [
            {k: p[k] for k in ("page", "returned", "hits", "events")} for p in pages]}
        if "failure" in result:
            trace["failure"] = result["failure"]
        row["retrieval"] = trace
        if not pages:
            row.update(status="blocked", reason=result["failure"]["events"][-1])
        else:
            records = [item for p in pages for item in p["records"]]
            views = {}
            log["sources"], found, conflicts = merge_candidates(log["sources"], records, key, views=views)
            if views:
                trace["same_publication"] = views
            returned = sum(p["returned"] for p in pages)
            trace.update(returned=returned, unidentified=returned - len(records), conflicts=conflicts,
                         repeated=len(records) - len(found) - len(conflicts))
            row.update(status="run", found=found, hits=pages[0]["hits"],
                       scope=f"{len(pages)} page(s), {returned} returned, {len(found)} unique leads. "
                             f"Stop: {result['stop']}. Metadata only. No screening assumed.")
            if len(found) > row["hits"]:
                trace["reported_hits"] = row.pop("hits")
    report(log)
    return log
