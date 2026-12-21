"""Reconcile a local search and screening log. Never decide eligibility."""

import argparse
import json
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

import utvalgsflyt
from forskningsdata import KEY, entries, read_json, record, text, unique_id

STATUSES = (
    "duplicate", "pending_screen", "excluded_screen", "pending_retrieval",
    "not_retrieved", "pending_full_text", "excluded_full_text", "included",
)


def search_counts(log):
    counts = {}
    for raw in entries(log, "searches", "Log"):
        search = record(raw, "Search")
        key = unique_id(search, counts, "Search")
        for field in ("database", "query", "filters"):
            text(search, field, key)
        when = text(search, "date", key)
        try:
            if date.fromisoformat(when).isoformat() != when:
                raise ValueError
        except ValueError:
            raise ValueError(f"{key}: expected a calendar date (YYYY-MM-DD)") from None
        hits = search.get("hits")
        if type(hits) is not int or hits < 0:
            raise ValueError(f"{key}: hits must be a non-negative integer")
        counts[key] = {"hits": hits, "exported": 0}
    if not counts:
        raise ValueError("Log: expected at least one executed search")
    return counts


def link_studies(row, key, studies):
    ids = entries(row, "study_ids", key)
    if not ids:
        raise ValueError(f"{key}: included reports need study_ids")
    seen = set()
    for study in ids:
        if not isinstance(study, str) or not KEY.fullmatch(study):
            raise ValueError(f"{key}: invalid study ID")
        if study in seen:
            raise ValueError(f"{key}: duplicate study ID {study!r}")
        seen.add(study)
        studies[study].append(key)


def audit(data, *, details=False):
    """Count records, reports and studies separately, retaining unresolved steps."""
    log = record(data, "Log")
    text(log, "question", "Log")
    text(log, "criteria", "Log")
    searches = search_counts(log)
    stages = {key: Counter() for key in searches}
    if "records" not in log:
        raise ValueError("Log: expected records, even for an empty export")
    statuses = {}
    duplicates = {}
    studies = defaultdict(list)
    reasons = Counter()
    review = []
    for raw in entries(log, "records", "Log"):
        row = record(raw, "Record")
        key = unique_id(row, statuses, "Record")
        text(row, "title", key)
        search = text(row, "search", key)
        if search not in searches:
            raise ValueError(f"{key}: unknown search {search!r}")
        searches[search]["exported"] += 1
        status = text(row, "status", key)
        if status not in STATUSES:
            raise ValueError(f"{key}: unknown status {status!r}")
        statuses[key] = status
        stages[search][status] += 1
        if status.startswith("pending_"):
            review.append(f"{key}: {status}")
        if status == "duplicate":
            duplicates[key] = text(row, "duplicate_of", key)
        elif "duplicate_of" in row:
            raise ValueError(f"{key}: only duplicates can have duplicate_of")
        if status in ("duplicate", "excluded_screen", "not_retrieved", "excluded_full_text"):
            reason = text(row, "reason", key)
            if status == "excluded_full_text":
                reasons[reason] += 1
        if status in ("included", "excluded_full_text"):
            text(row, "location", key)
        if status == "included":
            link_studies(row, key, studies)
        elif "study_ids" in row:
            raise ValueError(f"{key}: only included reports can have study_ids")

    for key, target in duplicates.items():
        if target not in statuses or statuses[target] == "duplicate":
            raise ValueError(f"{key}: duplicate_of must point directly to a retained record")
    for key, search in searches.items():
        gap = search["hits"] - search["exported"]
        if gap < 0:
            raise ValueError(f"{key}: more records than hits")
        if gap:
            review.append(f"{key}: {gap} hits missing from export")

    count = Counter(statuses.values())
    screened = len(statuses) - count["duplicate"] - count["pending_screen"]
    sought = screened - count["excluded_screen"]
    assessed = count["excluded_full_text"] + count["included"]
    flow = {
        "identified": sum(search["hits"] for search in searches.values()),
        "exported": len(statuses),
        "duplicates": count["duplicate"],
        "pending_screen": count["pending_screen"],
        "screened": screened,
        "excluded_screen": count["excluded_screen"],
        "reports_sought": sought,
        "pending_retrieval": count["pending_retrieval"],
        "not_retrieved": count["not_retrieved"],
        "pending_full_text": count["pending_full_text"],
        "reports_assessed": assessed,
        "excluded_full_text": count["excluded_full_text"],
        "included_reports": count["included"],
        "included_studies": len(studies),
    }
    result = {"searches": searches, "flow": flow, "full_text_reasons": reasons,
              "reports_by_study": studies, "review": review}
    if details:
        result["by_search"] = {
            key: {"unexported": counts["hits"] - counts["exported"],
                  **{status: stages[key][status] for status in STATUSES}}
            for key, counts in searches.items()
        }
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", type=Path)
    output = parser.add_mutually_exclusive_group()
    output.add_argument("--details", action="store_true", help="Break down statuses and unexported hits per search")
    output.add_argument("--text", choices=utvalgsflyt.LANGUAGES, help="Show counts only in the selected language")
    args = parser.parse_args()
    try:
        result = audit(read_json(args.log), details=args.details)
        counts = utvalgsflyt.reconcile(result)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(utvalgsflyt.summary(counts, args.text) if args.text else json.dumps(result, ensure_ascii=False, indent=2))
    if result["review"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
