"""Preview a Devin task offline, submit a reviewed request or check one session."""

import argparse
from hashlib import sha256
from http.client import HTTPException, HTTPSConnection
import json
import os
from pathlib import Path
import re
import sys

from forskningsdata import distinct_fields, invalid_constant

MAX_BRIEF_BYTES = 8192
MAX_RESPONSE_BYTES = 512 * 1024
SAMPLE_REPO = "example-owner/study-tools"
SESSION_ID = re.compile(r"devin-[A-Za-z0-9_-]+")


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


def session_summary(raw, org, expected_id):
    """Expose only session metadata, never arbitrary links, titles, attachments or messages."""
    data = parse_json(raw)
    if not isinstance(data, dict) or data.get("org_id") != org:
        raise ValueError()
    session_id = data.get("session_id")
    if not isinstance(session_id, str) or not SESSION_ID.fullmatch(session_id):
        raise ValueError()
    if expected_id and session_id != expected_id:
        raise ValueError()
    if data.get("status") not in ("new", "claimed", "running", "exit", "error", "suspended", "resuming"):
        raise ValueError()
    result = {"session_id": session_id, "status": data["status"]}
    if data.get("status_detail") in (
        "working", "waiting_for_user", "waiting_for_approval", "finished", "inactivity",
        "user_request", "usage_limit_exceeded", "out_of_credits", "out_of_quota",
        "no_quota_allocation", "payment_declined", "org_usage_limit_exceeded",
        "user_usage_limit_exceeded", "total_session_limit_exceeded", "contract_expired", "error",
    ):
        result["status_detail"] = data["status_detail"]
    for suffix in (session_id, session_id.removeprefix("devin-")):
        if data.get("url") == f"https://app.devin.ai/sessions/{suffix}":
            result["url"] = data["url"]
    return result


def request_session(org, *, session_id=None, body=None):
    """Make one API v3 call without following redirects or retrying a possible creation."""
    key = os.environ.get("DEVIN_API_KEY", "")
    if not re.fullmatch(r"cog_[!-~]+", key):
        raise ValueError("Configure a Devin v3 token in DEVIN_API_KEY through your secret manager.")
    headers = {"Authorization": "Bearer " + key, "Accept": "application/json"}
    path = f"/v3/organizations/{org}/sessions"
    payload = None
    if session_id is not None:
        if not SESSION_ID.fullmatch(session_id):
            raise ValueError("Use a session ID starting with devin-.")
        path += "/" + session_id
    else:
        payload = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    message = "Could not verify the Devin response."
    try:
        connection = HTTPSConnection("api.devin.ai", timeout=15)
        try:
            connection.request("GET" if session_id else "POST", path, body=payload, headers=headers)
            with connection.getresponse() as response:
                if response.status == 200:
                    raw = response.read(MAX_RESPONSE_BYTES + 1)
                    if len(raw) <= MAX_RESPONSE_BYTES:
                        return session_summary(raw, org, session_id)
                else:
                    message = f"Devin returned HTTP {response.status}."
        finally:
            connection.close()
    except (OSError, HTTPException, ValueError, RecursionError):
        pass
    if session_id is None:
        message += " Check Devin for an existing session before retrying."
    raise ValueError(message)


def run(args):
    org = os.environ.get("DEVIN_ORG_ID", "")
    if (org or args.command != "preview") and not re.fullmatch(r"org-[A-Za-z0-9_-]+", org):
        raise ValueError("Expected an organization ID starting with org- in DEVIN_ORG_ID.")
    if args.command == "status":
        return request_session(org, session_id=args.session_id)

    brief = read_brief(args.brief)
    body = session_body(brief, args.max_acu)
    sample = brief["repository"].lower() == SAMPLE_REPO
    if args.command == "preview":
        preview = {"sent": False, "organization": org or None, "body": body}
        if org and not sample:
            preview["review_code"] = review_code(org, body)
        return preview
    if sample:
        raise ValueError("The example is for offline practice. Select your own repository.")
    if args.confirm != review_code(org, body):
        raise ValueError("Review code mismatch. Preview the task and budget again.")
    return request_session(org, body=body)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    preview = commands.add_parser("preview", help="Print the proposed request offline.")
    create = commands.add_parser("create", allow_abbrev=False, help="Start one potentially billable session.")
    for command in (preview, create):
        command.add_argument("brief", type=Path, help="A short JSON task specification.")
        command.add_argument("--max-acu", required=True, type=int, help="Requested session limit in ACUs.")
    create.add_argument("--confirm", required=True, help="Review code from the authorized preview.")
    status = commands.add_parser("status", help="Request the current status once.")
    status.add_argument("session_id", help="Session identifier beginning with devin-.")
    try:
        result = run(parser.parse_args(argv))
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
