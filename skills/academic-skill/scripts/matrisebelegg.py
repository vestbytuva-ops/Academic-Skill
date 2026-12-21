"""Match an extraction to its own claim, report and passage in a research ledger."""

import unicodedata
from collections import defaultdict

import sjekk_forskningslogg as research


def label(value):
    return unicodedata.normalize("NFC", " ".join(value.split()).casefold())


def passages(ledger):
    """Index only after the research ledger has been validated."""
    index = defaultdict(list)
    for claim in ledger.get("claims", []):
        key = claim["id"].strip()
        for number, entry in enumerate(claim.get("evidence", []), 1):
            where = entry.get("location")
            if isinstance(where, str) and where.strip():
                index[key, entry["source"].strip(), label(where)].append((number, entry))
    return index


def check(rows, selection, ledger, summary):
    audit = research.report(ledger, selection)
    summary["scope"] = audit["scope"]
    review = summary["review"]
    if audit["review"]:
        review.append({"code": "ledger_review", "checks": len(audit["review"])})
    sources = {source["id"].strip(): source for source in ledger.get("sources", [])}
    titles = {r["id"].strip(): label(r["title"]) for r in selection["records"]}
    index = passages(ledger)
    summary["linked_rows"] = []
    for row in rows:
        key = row.fields["claim_id"]
        source = row.link[1]
        if not key:
            if row.fields["status"] in ("count", "text"):
                review.append({"code": "missing_claim", "row": row.number})
            continue
        choices = index.get((key, source, label(row.fields["location"])), [])
        if len(choices) != 1:
            code = "ambiguous_passage" if choices else "missing_passage"
            review.append({"code": code, "row": row.number})
            continue
        _, entry = choices[0]
        metadata = sources[source]
        if (label(metadata["title"]) != titles[source] or metadata["access"].strip() not in research.READABLE
                or entry["assessment"].strip() != "supports" or not entry.get("quote")):
            review.append({"code": "insufficient_evidence", "row": row.number})
            continue
        summary["linked_rows"].append(row.number)
