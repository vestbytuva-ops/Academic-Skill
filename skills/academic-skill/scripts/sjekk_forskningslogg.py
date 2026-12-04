"""Check a research ledger for recorded evidence and unresolved claims."""

import argparse
import json
from pathlib import Path
import re


ACCESS = ("full-text", "excerpt", "abstract", "metadata", "missing")
ASSESSMENTS = ("supports", "limits", "contradicts", "pending")
READABLE = ("full-text", "excerpt")
KEY = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]*")


def record(value, context):
    if not isinstance(value, dict):
        raise ValueError(f"{context}: expected a JSON object")
    return value


def entries(entry, field, context):
    values = entry.get(field, [])
    if not isinstance(values, list):
        raise ValueError(f"{context}: {field} must be a list")
    return values


def text(entry, field, context):
    value = entry.get(field)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{context}: {field} must be non-empty text")
    return value.strip()


def unique_id(entry, seen, context):
    value = text(entry, "id", context)
    if not KEY.fullmatch(value) or value in seen:
        raise ValueError(f"{context}: invalid or duplicate ID {value!r}")
    return value


def audit(data):
    """Return recorded sources, claims and review items. Read no external files."""
    log = record(data, "Ledger")
    text(log, "question", "Ledger")
    sources = {}
    for raw in entries(log, "sources", "Ledger"):
        source = record(raw, "Source")
        key = unique_id(source, sources, "Source")
        text(source, "title", key)
        text(source, "locator", key)
        access = text(source, "access", key)
        if access not in ACCESS:
            raise ValueError(f"{key}: access must be one of {', '.join(ACCESS)}")
        sources[key] = access

    claims = set()
    review = []
    for raw in entries(log, "claims", "Ledger"):
        claim = record(raw, "Claim")
        key = unique_id(claim, claims, "Claim")
        claims.add(key)
        text(claim, "text", key)
        supported = False
        for raw_evidence in entries(claim, "evidence", key):
            evidence = record(raw_evidence, key)
            source = text(evidence, "source", key)
            if source not in sources:
                raise ValueError(f"{key}: unknown source {source!r}")
            assessment = text(evidence, "assessment", key)
            if assessment not in ASSESSMENTS:
                raise ValueError(f"{key}: assessment must be one of {', '.join(ASSESSMENTS)}")
            if assessment != "pending":
                text(evidence, "location", key)
            if assessment == "supports" and sources[source] in READABLE:
                supported = True
            else:
                review.append(f"{key}: {source} ({assessment}, {sources[source]})")
        if not supported:
            review.append(f"{key}: no recorded support from a full text or excerpt")
    if not claims:
        review.append("Ledger: no claims recorded")
    return len(sources), len(claims), review


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ledger", type=Path)
    args = parser.parse_args()
    try:
        source_count, claim_count, review = audit(json.loads(args.ledger.read_text(encoding="utf-8-sig")))
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    for item in review:
        print("REVIEW " + item)
    print(f"{source_count} sources, {claim_count} claims, {len(review)} review items")
    if review:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
