"""Prepare or check a literature matrix against the included studies and optional local evidence."""

import argparse
import json
from pathlib import Path

from forskningsdata import read_json, record, write_new
from litteraturmatrise import analyze, template
from matrisetekst import LANGUAGES, markdown
from utvalgstabell import DELIMITERS


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("log", type=Path, help="JSON selection log")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--template", type=Path, metavar="NEW.csv", help="Start one row per study and report link")
    mode.add_argument("--matrix", type=Path, metavar="FILLED.csv", help="Check a filled or partial matrix")
    parser.add_argument("--delimiter", choices=tuple(DELIMITERS), help="Template only, default semicolon")
    parser.add_argument("--ledger", type=Path, help="Research ledger covering the included reports")
    parser.add_argument("--source", nargs=2, action="append", default=[], metavar=("ID", "FILE"),
                        help="Compare recorded passages to local files. Repeat for each report.")
    parser.add_argument("--markdown", type=Path, metavar="NEW.md", help="Export findings, including free text")
    parser.add_argument("--language", choices=tuple(LANGUAGES), help="Markdown labels only, default nb")
    args = parser.parse_args()
    if args.template and (args.ledger or args.source or args.markdown):
        parser.error("Use --matrix for evidence checks and Markdown")
    if args.matrix and args.delimiter:
        parser.error("--delimiter requires --template")
    if args.language and not args.markdown:
        parser.error("--language requires --markdown")
    if args.source and not args.ledger:
        parser.error("--source requires --ledger")
    try:
        log = read_json(args.log)
        if args.template:
            content, report = template(log, args.delimiter or "semicolon")
            write_new(args.template, content, ".csv")
            report["template_written"] = True
        else:
            ledger = record(read_json(args.ledger), "Ledger") if args.ledger else None
            rows, report = analyze(log, args.matrix, ledger=ledger, bindings=args.source)
            if args.markdown:
                body = markdown(rows, report, args.language or "nb")
                write_new(args.markdown, body.encode("utf-8"), ".md")
                report["markdown_written"] = True
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(report, allow_nan=False, indent=2))
    if report.get("review"):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
