"""Create a screening template or compare two independent sets of recorded choices."""

import argparse
import json
from pathlib import Path

from forskningsdata import read_json, write_new
from samlesing import LABELS, compare, read_pair, summary
from sjekk_litteraturutvalg import audit
from utvalgstabell import DELIMITERS
from utvalgsvedtak import apply_decisions, draft
from vurderingsskjema import PENDING, tasks, template


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("log", type=Path, help="JSON selection log")
    parser.add_argument("--stage", choices=tuple(PENDING), required=True)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--template", type=Path, metavar="NEW.csv", help="Create a blank CSV for pending records")
    mode.add_argument("--reviews", type=Path, nargs=2, metavar=("FIRST.csv", "SECOND.csv"))
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--decision-sheet", type=Path, metavar="NEW.csv", help="Prepare a joint decision sheet")
    action.add_argument("--decisions", type=Path, metavar="FINAL.csv", help="Use the reviewed joint decisions")
    parser.add_argument("--output", type=Path, metavar="NEW.json", help="New selection log for --decisions")
    parser.add_argument("--delimiter", choices=tuple(DELIMITERS), help="CSV output only, default semicolon")
    parser.add_argument("--text", choices=tuple(LABELS), help="Show a comparison without record IDs or notes")
    args = parser.parse_args()
    if args.text and (args.template or args.decision_sheet or args.decisions):
        parser.error("--text requires --reviews without a file export")
    if args.template and (args.decision_sheet or args.decisions):
        parser.error("Joint decisions require --reviews")
    if bool(args.output) != bool(args.decisions):
        parser.error("Use --decisions and --output together")
    if args.delimiter and not (args.template or args.decision_sheet):
        parser.error("--delimiter requires a CSV output")
    try:
        log = read_json(args.log)
        assigned = tasks(log, args.stage)
        if args.template:
            write_new(args.template, template(assigned, args.delimiter or "semicolon"), ".csv")
            result = {"assigned": len(assigned), "template_written": True}
        else:
            first, second = read_pair(assigned, args.reviews)
            result = compare(assigned, first, second)
            if args.decision_sheet:
                ready = all(first.get(key) and second.get(key) for key in assigned)
                if ready:
                    content = draft(assigned, first, second, args.delimiter or "semicolon")
                    write_new(args.decision_sheet, content, ".csv")
                result["decision_sheet_written"] = ready
            elif args.decisions:
                updated = apply_decisions(log, args.stage, first, second, args.decisions)
                checks = audit(updated)
                payload = json.dumps(updated, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
                write_new(args.output, payload.encode("utf-8"), ".json")
                result["initial_review"] = result.pop("review")
                result.update(log_written=True, flow=checks["flow"], remaining_checks=len(checks["review"]))
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(summary(result, args.stage, args.text) if args.text
          else json.dumps({"stage": args.stage, **result}, allow_nan=False, indent=2))
    if result.get("review"):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
