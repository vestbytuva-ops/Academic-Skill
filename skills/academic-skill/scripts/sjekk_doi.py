"""Check CSL JSON against DOI metadata. No network request is made by default."""

import argparse
import json
from pathlib import Path

import doidata
import sjekk_referanser as references
from forskningsdata import read_json


def plan(items, only=()):
    """Preserve original positions, even for missing identifiers and repeated DOIs."""
    base = references.audit(items)
    selected = set(only)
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
            review.append(f"Reference {index}: {row['status']}")
        else:
            identifiers[token] = None
        rows.append(row)
    if selected - {row["id"] for row in rows}:
        raise ValueError("Requested ID not found in CSL JSON")
    return {"scope": "plan", "entries": rows, "unique_dois": list(identifiers),
            "bibliography_review": base["review"], "review": review}


def compare_rows(result, items, registries):
    """Keep source-specific results so one matching service cannot hide a conflict."""
    if not registries:
        return result
    result["scope"] = "metadata"
    for row in result["entries"]:
        token = row["doi"]
        if not token:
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
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("references", type=Path, help="CSL JSON array")
    parser.add_argument("--id", action="append", default=[], help="Select a reference ID. Repeat for more IDs.")
    for provider in doidata.PROVIDERS:
        parser.add_argument("--" + provider, action="append", type=Path, default=[], metavar="JSON",
                            help=f"Saved {provider} work or array of works. Repeat for separate files.")
    args = parser.parse_args()
    try:
        items = read_json(args.references)
        result = plan(items, args.id)
        registries = {}
        for name in doidata.PROVIDERS:
            paths = getattr(args, name)
            if paths:
                registries[name] = doidata.index_records(name, (read_json(p) for p in paths))
        result["offline"] = list(registries)
        compare_rows(result, items, registries)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2, allow_nan=False))
    if result["review"] or result["bibliography_review"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
