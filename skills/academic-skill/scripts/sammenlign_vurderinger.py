"""Create a screening template or compare two independent sets of recorded choices."""

import argparse
import json
from pathlib import Path

from forskningsdata import read_json, write_new
from samlesing import compare, read_pair
from utvalgstabell import DELIMITERS
from vurderingsskjema import PENDING, tasks, template


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("log", type=Path, help="JSON selection log")
    parser.add_argument("--stage", choices=tuple(PENDING), required=True)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--template", type=Path, metavar="NEW.csv", help="Create a blank CSV for pending records")
    mode.add_argument("--reviews", type=Path, nargs=2, metavar=("FIRST.csv", "SECOND.csv"))
    parser.add_argument("--delimiter", choices=tuple(DELIMITERS), help="CSV output only, default semicolon")
    args = parser.parse_args()
    if args.delimiter and not args.template:
        parser.error("--delimiter requires a CSV output")
    try:
        assigned = tasks(read_json(args.log), args.stage)
        if args.template:
            write_new(args.template, template(assigned, args.delimiter or "semicolon"), ".csv")
            result = {"assigned": len(assigned), "template_written": True}
        else:
            first, second = read_pair(assigned, args.reviews)
            result = compare(assigned, first, second)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps({"stage": args.stage, **result}, allow_nan=False, indent=2))
    if result.get("review"):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
