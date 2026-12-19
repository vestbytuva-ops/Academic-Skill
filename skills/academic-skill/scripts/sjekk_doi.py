"""Check CSL JSON against DOI metadata. No network request is made by default."""

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import doidata
import doioppslag
import sjekk_referanser as references
from forskningsdata import entries, read_json


def plan(items, only=()):
    """Preserve original positions, even for missing identifiers and repeated DOIs."""
    selected = set(only)
    base = references.audit(items, only=selected)
    rows = []
    identifiers = {}
    review = []
    for index, item in enumerate(items, 1):
        key = references.reference_id(item["id"], f"Reference {index}")
        if selected and key not in selected:
            continue
        token = references.doi_key(item.get("DOI"))
        row = {"entry": index, "id": key, "doi": token}
        if not token:
            row["status"] = "invalid_doi" if "DOI" in item else "missing_doi"
        elif not doioppslag.lookup_allowed(token):
            # A bare DOI with a query-like suffix may contain private URL data.
            row.update(doi=None, status="manual_doi")
        else:
            identifiers[token] = None
        if "status" in row:
            review.append(f"Reference {index}: {row['status']}")
        rows.append(row)
    return {"scope": "plan", "entries": rows, "unique_dois": list(identifiers),
            "bibliography_review": base["review"], "review": review}


def compare_rows(result, items, registries):
    """Keep source-specific results so one matching service cannot hide a conflict."""
    if not registries:
        return result
    result["scope"] = "metadata"
    summary = {"selected": len(result["entries"]), "compared_all": 0, "incomplete": 0,
               "field_discrepancies": 0, "retraction_signals": 0, "update_notices": 0}
    for row in result["entries"]:
        token = row["doi"]
        if not token:
            summary["incomplete"] += 1
            continue
        checks = row["checks"] = {}
        for provider, records in registries.items():
            label = f"Reference {row['entry']}, {provider}"
            work = records.get(token)
            if not isinstance(work, doidata.Work):
                reason = work or "not_in_snapshot"
                checks[provider] = {"status": reason}
                result["review"].append(f"{label}: {reason}")
                continue
            details = doidata.compare(items[row["entry"] - 1], work)
            checks[provider] = {"status": "compared", **details}
            for field, state in details["fields"].items():
                if state != "match":
                    result["review"].append(f"{label}: {field} {state}")
            for event in details["notices"]:
                result["review"].append(f"{label}: {event['relation']} {event['kind']}")
        if all(check["status"] == "compared" for check in checks.values()):
            summary["compared_all"] += 1
        else:
            summary["incomplete"] += 1
        if any(state != "match" for check in checks.values() for state in check.get("fields", {}).values()):
            summary["field_discrepancies"] += 1
        events = {(event["relation"], event["kind"]) for check in checks.values()
                  for event in check.get("notices", [])}
        if events & {("updated_by", "retraction"), ("flag", "is_retracted"), ("linked_notice", "retraction")}:
            summary["retraction_signals"] += 1
        if any(relation == "updates" for relation, _ in events):
            summary["update_notices"] += 1
    result["summary"] = summary
    return result


def audit(items, *, only=(), offline=None, online=()):
    """Validate the complete request before opening a network connection."""
    result = plan(items, only)
    registries = dict(offline or {})
    result["offline"] = list(registries)
    result["online"] = list(dict.fromkeys(online))
    if set(result["online"]) - doidata.PROVIDERS.keys():
        raise ValueError("Unknown provider")
    if registries.keys() & set(online):
        raise ValueError("Choose either a snapshot or a live lookup for each provider")
    if online and only:
        selected_ids = [row["id"] for row in result["entries"]]
        if len(set(selected_ids)) != len(selected_ids):
            raise ValueError("Resolve repeated CSL IDs before looking up a selected ID")
    if online:
        for row in result["entries"]:
            item = items[row["entry"] - 1]
            for author in entries(item, "author", "CSL"):
                if not isinstance(author, dict):
                    raise ValueError("Expected CSL author objects")
        if result["unique_dois"]:
            result["lookup_started_utc"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        for provider in result["online"]:
            keys = result["unique_dois"]
            registries[provider] = doioppslag.fetch(provider, keys) if keys else {}
    return compare_rows(result, items, registries)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("references", type=Path, help="CSL JSON array")
    parser.add_argument("--id", action="append", default=[], help="Select a reference ID. Repeat for more IDs.")
    parser.add_argument("--online", action="append", choices=tuple(doidata.PROVIDERS), default=[],
                        help="Send only the selected DOIs to this registry. Repeat to choose both.")
    for provider in doidata.PROVIDERS:
        parser.add_argument("--" + provider, action="append", type=Path, default=[], metavar="JSON",
                            help=f"Saved {provider} work or array of works. Repeat for separate files.")
    args = parser.parse_args()
    try:
        items = read_json(args.references)
        registries = {}
        for name in doidata.PROVIDERS:
            paths = getattr(args, name)
            if paths:
                registries[name] = doidata.index_records(name, (read_json(p) for p in paths))
        result = audit(items, only=args.id, offline=registries, online=args.online)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2, allow_nan=False))
    if result["review"] or result["bibliography_review"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
