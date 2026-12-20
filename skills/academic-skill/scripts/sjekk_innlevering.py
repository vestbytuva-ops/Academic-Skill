"""Inspect a local submission and report the limits of the review."""

import argparse
import json
from pathlib import Path

import innleveringskrav
from forskningsdata import read_json, record
from innleveringsfil import read_manuscript
from innleveringsrapport import render
from manuskontroll import check_identity, cross_references, review_text


def audit(manuscript, plan=None, *, complete=False, check_labels=False):
    incomplete = manuscript.gaps or "word_outside_body" in manuscript.notes
    scope = "complete" if complete and not incomplete else "partial"
    result = {
        "format": manuscript.format, "scope": scope, "blocks": len(manuscript.blocks),
        "gaps": list(manuscript.gaps), "review": [{"code": code} for code in manuscript.notes],
    }
    result["review"].extend(review_text(manuscript))
    if plan is not None:
        innleveringskrav.apply(manuscript, plan, result)
    else:
        innleveringskrav.word_count(manuscript, {}, result)
    if check_labels or "cross_references" in (plan or {}):
        rule = (plan or {}).get("cross_references", {})
        skipped, _ = innleveringskrav.excluded_sections(manuscript, rule, result["review"], "cross_references")
        cross_references(manuscript, result, skipped)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("manuscript", type=Path)
    parser.add_argument("--requirements", type=Path, help="Local JSON checklist from the assignment")
    parser.add_argument("--cross-references", action="store_true", help="Compare figure and table numbers")
    parser.add_argument("--anonymous", action="store_true", help="Locate selected identity markers without printing values")
    parser.add_argument("--complete", action="store_true", help="All relevant parts have been supplied")
    parser.add_argument("--text", choices=("nb", "en"), help="Short review in Norwegian or English instead of JSON")
    args = parser.parse_args()
    try:
        plan = record(read_json(args.requirements), "Requirements") if args.requirements else None
        manuscript = read_manuscript(args.manuscript, anonymous=args.anonymous)
        result = audit(manuscript, plan, complete=args.complete, check_labels=args.cross_references)
        if args.anonymous:
            check_identity(manuscript, args.manuscript.name, result)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(render(result, args.text) if args.text else json.dumps(result, indent=2, allow_nan=False))
    if result["review"] or result["gaps"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
