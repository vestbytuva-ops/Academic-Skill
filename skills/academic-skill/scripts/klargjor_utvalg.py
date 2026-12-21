"""Prepare an editable screening log from one CSL JSON export per search."""

import argparse
import json
from collections import defaultdict
from pathlib import Path

from forskningsdata import read_json, record, text
from sjekk_litteraturutvalg import audit
from sjekk_referanser import doi_key, reference_id


def prepare(plan, exports):
    """Preserve earlier decisions. New records always await screening."""
    plan = record(plan, "Search plan")
    log = {"records": [], **plan}
    initial = audit(log)["searches"]
    rows = list(log["records"])
    added = 0
    imported = set()
    original_ids = defaultdict(list)
    for search, items in exports:
        if search not in initial:
            raise ValueError(f"Unknown search {search!r}")
        if search in imported or initial[search]["exported"]:
            raise ValueError(f"{search}: already imported. Use a separate search ID for an update.")
        imported.add(search)
        if not isinstance(items, list):
            raise ValueError(f"{search}: expected a CSL JSON array")
        for index, item in enumerate(items, 1):
            key = f"{search}.{index}"
            entry = record(item, key)
            row = {
                "id": key, "search": search,
                "original_id": reference_id(entry.get("id"), key),
                "title": text(entry, "title", key), "status": "pending_screen",
            }
            if "DOI" in entry:
                row["DOI"] = text(entry, "DOI", key)
            original_ids[search, row["original_id"]].append(key)
            rows.append(row)
            added += 1

    log["records"] = rows
    counts = audit(log)["searches"]
    gaps = {key: values["hits"] - values["exported"] for key, values in counts.items()
            if values["hits"] != values["exported"]}
    by_doi = defaultdict(list)
    for row in rows:
        doi = doi_key(row.get("DOI"))
        if doi and row["status"] != "duplicate":
            by_doi[doi].append(row["id"])
    candidates = [ids for ids in by_doi.values() if len(ids) > 1]
    summary = {"added": added, "export_gaps": gaps, "possible_duplicates": candidates}
    repeated = [ids for ids in original_ids.values() if len(ids) > 1]
    if repeated:
        summary["reused_original_ids"] = repeated
    return log, summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path, help="Search plan or earlier log with new search IDs")
    parser.add_argument("--export", action="append", nargs=2, required=True, metavar=("SEARCH_ID", "CSL_JSON"))
    parser.add_argument("--output", type=Path, required=True, help="New JSON file. Existing files are protected.")
    args = parser.parse_args()
    try:
        if args.output.suffix.lower() != ".json":
            raise ValueError("Choose a new .json file")
        exports = ((key, read_json(Path(path))) for key, path in args.export)
        log, summary = prepare(read_json(args.plan), exports)
        content = json.dumps(log, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
        with args.output.open("xb") as output:
            output.write(content.encode("utf-8"))
        print(json.dumps(summary, indent=2))
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
