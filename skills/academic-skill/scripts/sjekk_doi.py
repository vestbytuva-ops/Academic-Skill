"""Plan a DOI check from CSL JSON. No network request is made by default."""

import argparse
import json
from pathlib import Path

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
            identifiers.setdefault(token, []).append(index)
        rows.append(row)
    if selected - {row["id"] for row in rows}:
        raise ValueError("Requested ID not found in CSL JSON")
    return {"scope": "plan", "entries": rows, "unique_dois": list(identifiers),
            "bibliography_review": base["review"], "review": review}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("references", type=Path, help="CSL JSON array")
    parser.add_argument("--id", action="append", default=[], help="Select a reference ID. Repeat for more IDs.")
    args = parser.parse_args()
    try:
        result = plan(read_json(args.references), args.id)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2, allow_nan=False))
    if result["review"] or result["bibliography_review"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
