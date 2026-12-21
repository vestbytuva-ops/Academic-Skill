"""Match an extraction to its own claim, report and passage in a research ledger."""

import unicodedata
from collections import defaultdict

import sjekk_forskningslogg as research
import tallbelegg
from kildetekst import direct_quotes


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


def compare_finding(row, quote, review):
    """Check count pairs and quoted text against this passage alone."""
    finding = row.fields["finding"]
    check_format = False
    if row.count:
        n, d = row.count
        result = tallbelegg.compare(f"{n}/{d}", [quote])
        check_format = result.get("check_format", False)
        if result["checked"] != 1 or result["unmatched"]:
            review.append({"code": "count_mismatch", "row": row.number})
    if finding:
        result = tallbelegg.compare(finding, [quote])
        check_format = check_format or result.get("check_format", False)
        if result["unmatched"]:
            review.append({"code": "finding_number_mismatch", "row": row.number})
        if result.get("check_order"):
            review.append({"code": "finding_number_order", "row": row.number})
        if direct_quotes(finding, [quote])["unmatched"]:
            review.append({"code": "finding_quote_mismatch", "row": row.number})
    if check_format:
        review.append({"code": "check_number_format", "row": row.number})


def check(rows, selection, ledger, summary, bindings):
    audit = research.report(ledger, selection, bindings=bindings)
    summary["scope"] = audit["scope"]
    review = summary["review"]
    if audit["review"]:
        review.append({"code": "ledger_review", "checks": len(audit["review"])})
    sources = {source["id"].strip(): source for source in ledger.get("sources", [])}
    titles = {r["id"].strip(): label(r["title"]) for r in selection["records"]}
    index = passages(ledger)
    matches = {(m["claim"], m["evidence"]): m["status"] for m in audit["matches"]}
    summary["linked_rows"] = []
    reused = defaultdict(list)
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
        number, entry = choices[0]
        metadata = sources[source]
        if (label(metadata["title"]) != titles[source] or metadata["access"].strip() not in research.READABLE
                or entry["assessment"].strip() != "supports" or not entry.get("quote")):
            review.append({"code": "insufficient_evidence", "row": row.number})
            continue
        if audit["scope"] == "source_files" and matches.get((key, number)) != "exact":
            review.append({"code": "check_source_file", "row": row.number})
            continue
        summary["linked_rows"].append(row.number)
        compare_finding(row, entry["quote"], review)
        if row.fields["status"] in ("count", "text"):
            # A report may cover several studies. One aggregate is not automatically
            # a separate observation for each study, even under different claim IDs.
            value = row.count or label(row.fields["finding"])
            reused[source, label(entry["quote"]), value].append(row)
    for group in reused.values():
        if len({row.link[0] for row in group}) > 1:
            review.append({"code": "shared_result", "rows": [row.number for row in group]})
