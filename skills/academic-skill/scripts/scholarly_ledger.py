"""Match stable identifiers without turning search leads into independent evidence."""
from collections import defaultdict
from copy import deepcopy
from urllib.parse import quote

from scholarly_index import VERSION_FIELDS, doi_value


def keys(row):
    doi = doi_value(row.get("doi", row.get("locator")))
    return {"doi:" + doi} if doi else set()


def identifiers(row):
    values = keys(row)
    if row.get("europepmc"):
        values.add("epmc:" + row["europepmc"])
    return values


def merge_candidates(sources, results, prefix):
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
            conflicts.append(number)
            continue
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
