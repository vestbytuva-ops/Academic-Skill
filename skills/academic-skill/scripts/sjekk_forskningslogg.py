"""Check a research ledger for recorded evidence and unresolved claims."""

import argparse
import json
from pathlib import Path

import sjekk_litteraturutvalg
import tallbelegg
from forskningsdata import entries, read_json, record, text, unique_id

ACCESS = ("full-text", "excerpt", "abstract", "metadata", "missing")
ASSESSMENTS = ("supports", "limits", "contradicts", "pending")
READABLE = ("full-text", "excerpt")


def comparison_title(item, key):
    return " ".join(text(item, "title", key).split()).casefold()


def report(data, selection=None):
    """Report what was checked, without reproducing the research text."""
    log = record(data, "Ledger")
    text(log, "question", "Ledger")
    sources = {}
    titles = {}
    for raw in entries(log, "sources", "Ledger"):
        source = record(raw, "Source")
        key = unique_id(source, sources, "Source")
        titles[key] = comparison_title(source, key)
        text(source, "locator", key)
        access = text(source, "access", key)
        if access not in ACCESS:
            raise ValueError(f"{key}: access must be one of {', '.join(ACCESS)}")
        sources[key] = access

    review = []
    allowed = set(sources)
    if selection is not None:
        result = sjekk_litteraturutvalg.audit(selection)
        review.extend(result["review"])
        allowed = {key for ids in result["reports_by_study"].values() for key in ids}
        for row in selection["records"]:
            key = row["id"].strip()
            if key in allowed and key in titles and titles[key] != comparison_title(row, key):
                review.append(f"{key}: report title differs between logs")
        for key in sorted(sources.keys() - allowed):
            review.append(f"{key}: source outside included reports")
        for key in sorted(allowed - sources.keys()):
            review.append(f"{key}: included report missing from ledger")

    claims = set()
    used = set()
    comparisons = []
    quote_count = 0
    for raw in entries(log, "claims", "Ledger"):
        claim = record(raw, "Claim")
        key = unique_id(claim, claims, "Claim")
        claims.add(key)
        statement = text(claim, "text", key)
        supported = False
        passages = []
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
            quote = text(evidence, "quote", key) if "quote" in evidence else None
            if quote:
                quote_count += 1
            used.add(source)
            if assessment == "supports" and sources[source] in READABLE and source in allowed:
                supported = True
                if quote:
                    passages.append(quote)
            else:
                review.append(f"{key}: {source} ({assessment}, {sources[source]})")
        if not supported:
            review.append(f"{key}: no recorded support from a full text or excerpt")
        if passages:
            result = tallbelegg.compare(statement, passages)
            comparisons.append({"claim": key, **result})
            for position in result["unmatched"]:
                review.append(f"{key}: quantity {position} not found in supporting quotes")
    if not claims:
        review.append("Ledger: no claims recorded")
    if selection is not None:
        for key in sorted((allowed & sources.keys()) - used):
            review.append(f"{key}: included report has no evidence entry")
    return {"scope": "recorded_quotes" if quote_count else "structure", "sources": len(sources),
            "claims": len(claims), "quotes_recorded": quote_count, "quantities": comparisons, "review": review}


def audit(data, selection=None):
    """Preserve the original counts-and-review API."""
    result = report(data, selection)
    return result["sources"], result["claims"], result["review"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ledger", type=Path)
    parser.add_argument("--selection", type=Path, help="Check the ledger against a full literature selection log")
    parser.add_argument("--json", action="store_true", help="Emit a structured report with the scope of the audit")
    args = parser.parse_args()
    try:
        selection = record(read_json(args.selection), "Selection") if args.selection else None
        result = report(read_json(args.ledger), selection)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    if args.json:
        print(json.dumps(result, indent=2, allow_nan=False))
    else:
        if result["scope"] == "structure":
            print("Scope: ledger structure. Source text and meaning have not been verified.")
        else:
            print("Scope: recorded quotes. The original files and meaning have not been verified.")
            count = sum(row["checked"] for row in result["quantities"])
            print(f"{result['quotes_recorded']} quotes recorded, {count} quantities compared")
        for item in result["review"]:
            print("REVIEW " + item)
        print(f"{result['sources']} sources, {result['claims']} claims, {len(result['review'])} review items")
    if result["review"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
