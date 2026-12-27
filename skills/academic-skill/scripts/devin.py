"""Preview a bounded engineering task for Devin without reading a project or its history."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re

from forskningsdata import distinct_fields, invalid_constant

MAX_BRIEF_BYTES = 8192
SAMPLE_REPO = "example-owner/study-tools"


def parse_json(raw):
    return json.loads(raw.decode("utf-8-sig"), object_pairs_hook=distinct_fields,
                      parse_constant=invalid_constant)


def read_brief(path):
    try:
        if not path.is_file():
            raise ValueError()
        with path.open("rb") as stream:
            raw = stream.read(MAX_BRIEF_BYTES + 1)
        if len(raw) > MAX_BRIEF_BYTES:
            raise ValueError()
        brief = parse_json(raw)
    except (ValueError, RecursionError, OSError):
        raise ValueError("Provide a readable UTF-8 JSON brief up to 8 KiB with unique fields.") from None
    if not isinstance(brief, dict) or set(brief) != {"repository", "revision", "task", "checks"}:
        raise ValueError("Use only repository, revision, task and checks.")
    for value in brief.values():
        if not isinstance(value, str) or not value.strip() or not value.isprintable():
            raise ValueError("Each field needs one non-empty line of plain text.")
        if re.search(r"cog_[\w-]+|gh[pousr]_\w+|github_pat_\w+|-----BEGIN .*PRIVATE KEY", value):
            raise ValueError("Remove possible credentials before preparing a handoff.")
    if not re.fullmatch(r"[A-Za-z0-9_-]+/[A-Za-z0-9_.-]+", brief["repository"]):
        raise ValueError("Provide a repository in owner/name form.")
    if not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_./-]*", brief["revision"]):
        raise ValueError("Provide a branch, tag or commit ID.")
    return brief


def session_body(brief, max_acu):
    if max_acu <= 0:
        raise ValueError("Choose a positive whole number of ACUs.")
    prompt = (
        f"Work only in {brief['repository']} at {brief['revision']}.\n"
        f"Task: {brief['task']}\n"
        f"Acceptance checks: {brief['checks']}\n"
        "Use synthetic data. Stop if the revision or required access is missing. "
        "Do not use secrets, start other sessions, push, open a PR, merge or deploy. "
        "Return a patch in this session, the checks you ran, their results and any limitations."
    )
    return {"prompt": prompt, "max_acu_limit": max_acu, "memory_enabled": False}


def review_code(org, body):
    """Detect changes to the destination, prompt, budget or settings since preview."""
    reviewed = json.dumps([org, body], sort_keys=True).encode()
    return sha256(reviewed).hexdigest()[:16]


def run(args):
    org = os.environ.get("DEVIN_ORG_ID", "")
    if org and not re.fullmatch(r"org-[A-Za-z0-9_-]+", org):
        raise ValueError("Expected an organization ID starting with org- in DEVIN_ORG_ID.")
    brief = read_brief(args.brief)
    body = session_body(brief, args.max_acu)
    preview = {"sent": False, "organization": org or None, "body": body}
    if org and brief["repository"] != SAMPLE_REPO:
        preview["review_code"] = review_code(org, body)
    return preview


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    preview = commands.add_parser("preview", help="Print the proposed request offline.")
    preview.add_argument("brief", type=Path, help="A short JSON task specification.")
    preview.add_argument("--max-acu", required=True, type=int, help="Requested session limit in ACUs.")
    try:
        result = run(parser.parse_args(argv))
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
