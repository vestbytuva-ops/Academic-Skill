"""Inspect a local submission and report the limits of the review."""

import argparse
import json
from pathlib import Path

from innleveringsfil import read_manuscript


def audit(manuscript, *, complete=False):
    scope = "complete" if complete and not manuscript.gaps else "partial"
    return {
        "format": manuscript.format, "scope": scope, "blocks": len(manuscript.blocks),
        "gaps": list(manuscript.gaps), "review": list(manuscript.notes),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("manuscript", type=Path)
    parser.add_argument("--complete", action="store_true", help="All relevant parts have been supplied")
    args = parser.parse_args()
    try:
        result = audit(read_manuscript(args.manuscript), complete=args.complete)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2, allow_nan=False))
    if result["review"] or result["gaps"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
