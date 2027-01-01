"""Check a research ledger for recorded evidence and unresolved claims."""

import argparse
import json
from pathlib import Path

import sjekk_litteraturutvalg
import sokespor
import tallbelegg
from forskningsdata import entries, read_json, record, text, unique_id
from kildetekst import Document, direct_quotes, read_pages, source_paths, validate_lines, wording_cues
from videotekst import Captions, window
from scan_evidence import ReviewedScan

ACCESS = ("full-text", "excerpt", "abstract", "metadata", "missing")
ASSESSMENTS = ("supports", "limits", "contradicts", "pending")
READABLE = ("full-text", "excerpt")


def comparison_title(item, key):
    return " ".join(text(item, "title", key).split()).casefold()


def locate(documents, source, quote, page, interval=None, region=None, lines=None):
    if not quote:
        return {"status": "no_quote"}
    if source not in documents:
        return {"status": "no_file"}
    document = documents[source]
    if isinstance(document, ReviewedScan):
        return document.locate(quote, page, region)
    if isinstance(document, Captions):
        return document.locate(quote, interval)
    return document.locate(quote, page, lines)


def compare_claim(key, statement, passages, review, comparisons, quotations):
    """Compare only passages that passed the selected access and location checks."""
    cues = wording_cues(statement, passages)
    for cue in cues:
        review.append(f"{key}: compare wording in context ({cue})")
    result = tallbelegg.compare(statement, passages)
    comparisons.append({"claim": key, **result})
    if result.get("check_format"):
        review.append(f"{key}: inspect ambiguous or unparsed numbers manually")
    if result.get("check_order"):
        review.append(f"{key}: quantities occur in a different order, check labels and time points")
    for position in result["unmatched"]:
        review.append(f"{key}: quantity {position} not found in supporting quotes")
    cited = direct_quotes(statement, passages)
    if cited["checked"]:
        quotations.append({"claim": key, **cited})
        for position in cited["unmatched"]:
            review.append(f"{key}: direct quotation {position} not found in a supporting passage")

    # Keep indices and labels separate from private claim text, passages and human-facing messages.
    checks = {"wording": cues, "quantities": result["unmatched"], "quotations": cited["unmatched"],
              "order": result.get("check_order"), "format": result.get("check_format")}
    return {name: value for name, value in checks.items() if value}


def report(data, selection=None, *, bindings=(), historical=False):
    """Check the ledger and optionally open only files explicitly bound by the caller."""
    if historical and bindings:
        raise ValueError("Historical snapshots cannot use current source files")
    log = record(data, "Ledger")
    text(log, "question", "Ledger")
    sources = {}
    titles = {}
    metadata = {}
    for raw in entries(log, "sources", "Ledger"):
        source = record(raw, "Source")
        key = unique_id(source, sources, "Source")
        titles[key] = comparison_title(source, key)
        text(source, "locator", key)
        access = text(source, "access", key)
        if access not in ACCESS:
            raise ValueError(f"{key}: access must be one of {', '.join(ACCESS)}")
        if type(source.get("numbered_speaker_labels", False)) is not bool:
            raise ValueError(f"{key}: numbered_speaker_labels must be a boolean")
        sources[key] = access
        metadata[key] = source

    documents, coverage, review = {}, {}, []
    paths = source_paths(bindings, sources)
    for key, path in paths.items():
        labels = metadata[key].get("numbered_speaker_labels", False)
        if labels and path.suffix.lower() not in (".txt", ".md"):
            raise ValueError(f"{key}: numbered_speaker_labels requires a text or Markdown transcript")
        if path.suffix.lower() == ".json":
            try:
                reading = ReviewedScan(record(read_json(path), "Visual review"), key)
            except (ValueError, KeyError, TypeError, AttributeError):
                raise ValueError(f"{key}: supply a completed visual review for this source") from None
            documents[key] = reading
            coverage[key] = reading.coverage
        elif path.suffix.lower() in (".vtt", ".srt"):
            track = metadata[key].get("track", "unknown")
            if track not in ("manual", "automatic", "translation", "unknown"):
                raise ValueError(f"{key}: invalid caption track type")
            if track != "manual":
                review.append(f"{key}: {track} captions, verify wording against the original")
            if "track_language" not in metadata[key]:
                review.append(f"{key}: record the caption language")
            else:
                text(metadata[key], "track_language", key)
            captions = Captions(path)
            documents[key] = captions
            coverage[key] = {**captions.coverage, "track": track}
            if captions.overlaps:
                review.append(f"{key}: overlapping cues, check timing and speakers")
        else:
            document = Document(read_pages(path), suffix=path.suffix.lower(), numbered_speaker_labels=labels)
            documents[key] = document
            coverage[key] = {"pages": len(document.pages), "unreadable_pages": document.gaps}
    matches = []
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
    quotations = []
    claim_checks = {}
    quote_count = 0
    missing_quotes = []
    for raw in entries(log, "claims", "Ledger"):
        claim = record(raw, "Claim")
        key = unique_id(claim, claims, "Claim")
        claims.add(key)
        statement = text(claim, "text", key)
        supported = False
        passages = []
        for index, raw_evidence in enumerate(entries(claim, "evidence", key), 1):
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
            page = evidence.get("page")
            if "page" in evidence and (type(page) is not int or page < 1 or not quote):
                raise ValueError(f"{key}: page requires a positive integer and a quote")
            lines = evidence.get("lines")
            if "lines" in evidence:
                validate_lines(lines, page)
                if historical:
                    review.append(f"{key}: {source} historical lines unverified")
                elif source not in paths or paths[source].suffix.lower() not in (".txt", ".md"):
                    raise ValueError(f"{key}: lines require a bound text source")
            interval = None
            region = text(evidence, "region", key) if "region" in evidence else None
            visual = isinstance(documents.get(source), ReviewedScan)
            if region and lines:
                raise ValueError(f"{key}: transcript lines cannot specify a visual region")
            if region and (page is None or source in documents and not visual):
                raise ValueError(f"{key}: a visual region requires a page, quote and matching review file")
            if region and not visual:
                review.append(f"{key}: {source} visual reading is unbound")
            is_caption = isinstance(documents.get(source), Captions)
            if "start" in evidence or "end" in evidence:
                interval = window(evidence.get("start"), evidence.get("end"))
                if page is not None or (source in documents and not is_caption):
                    raise ValueError(f"{key}: time intervals apply to caption files only")
                if not documents:
                    review.append(f"{key}: {source} interval not checked against a caption file")
            if is_caption:
                if page is not None:
                    raise ValueError(f"{key}: use a time interval instead of a caption page")
                if interval is None:
                    review.append(f"{key}: {source} evidence {index} needs a time interval")
            if quote:
                quote_count += 1
            elif assessment == "supports":
                missing_quotes.append(f"{key}: {source} evidence {index} has no recorded quote")
            if documents:
                result = locate(documents, source, quote, page, interval, region, lines)
                matches.append({"claim": key, "source": source, "evidence": index, **result})
                if result["status"] != "exact":
                    review.append(f"{key}: {source} evidence {index} ({result['status']})")
                    if result["status"] != "normalized":
                        quote = None
            if historical and lines:
                matches.append({"claim": key, "source": source, "evidence": index, "status": "no_file"})
                quote = None
            used.add(source)
            if (region or visual) and (not visual or result["status"] != "exact"):
                review.append(f"{key}: {source} needs the exact manually checked region")
                continue
            if assessment == "supports" and sources[source] in READABLE and source in allowed:
                supported = True
                if quote:
                    passages.append(quote)
            else:
                review.append(f"{key}: {source} ({assessment}, {sources[source]})")
        if not supported:
            review.append(f"{key}: no recorded support from a full text or excerpt")
        if passages:
            flags = compare_claim(key, statement, passages, review, comparisons, quotations)
            if flags:
                claim_checks[key] = flags
    if quote_count and not documents:
        review.extend(missing_quotes)
    for key in sorted(documents.keys() - used):
        review.append(f"{key}: supplied file has no evidence entry")
    if not claims:
        review.append("Ledger: no claims recorded")
    if selection is not None:
        for key in sorted((allowed & sources.keys()) - used):
            review.append(f"{key}: included report has no evidence entry")
    scope = "recorded_quotes" if quote_count else "structure"
    extra = {}
    if "searches" in log:
        extra["search_trace"], findings = sokespor.audit(log)
        review.extend(findings)
    return {**extra, "scope": "source_files" if documents else scope, "sources": len(sources), "coverage": coverage,
            "claims": len(claims), "quotes_recorded": quote_count, "matches": matches,
            "quantities": comparisons, "direct_quotes": quotations, "claim_checks": claim_checks, "review": review}


def audit(data, selection=None):
    """Preserve the original counts-and-review API."""
    result = report(data, selection)
    return result["sources"], result["claims"], result["review"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ledger", type=Path)
    parser.add_argument("--selection", type=Path, help="Check the ledger against a full literature selection log")
    parser.add_argument("--source", nargs=2, action="append", default=[], metavar=("ID", "FILE"),
                        help="Check quotes against a local .txt, .md, .pdf, visual review .json, .vtt or .srt file per source. Repeat for all IDs.")
    parser.add_argument("--json", action="store_true", help="Emit a structured report with the scope of the audit")
    args = parser.parse_args()
    try:
        selection = record(read_json(args.selection), "Selection") if args.selection else None
        result = report(read_json(args.ledger), selection, bindings=args.source)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    if args.json:
        print(json.dumps(result, indent=2, allow_nan=False))
    else:
        scopes = {"structure": "ledger structure", "recorded_quotes": "recorded quotes only",
                  "source_files": "passages in the supplied files"}
        print(f"Scope: {scopes[result['scope']]}. Meaning still requires a reader.")
        if "search_trace" in result:
            status = result["search_trace"]["status"]
            print("Searches: " + ", ".join(f"{len(ids)} {state}" for state, ids in status.items()))
        for source, coverage in result["coverage"].items():
            if coverage.get("visual_review"):
                print(f"{source}: {coverage['reviewed_regions']} visual readings checked against manual entries. "
                      "The original image was not reopened.")
            elif "cues" in coverage:
                print(f"{source}: {coverage['cues']} cues, caption text only. Audio and images unchecked.")
            elif coverage["unreadable_pages"]:
                print(f"{source}: blank or unreliable text on page(s) {coverage['unreadable_pages']}"
                      f" of {coverage['pages']}")
        for match in result["matches"]:
            where = f" on page(s) {match['pages']}" if match.get("pages") else ""
            for interval in match.get("ranges", []):
                where += f" {interval['start']}–{interval['end']}"
            if "other_pages" in match:
                where += f" found elsewhere on page(s) {match['other_pages']}"
            if "lines" in match:
                where += f", requested lines {match['lines']}"
            if "line" in match:
                where += f", extracted line {match['line']}"
            print(f"{match['claim']}: {match['source']} evidence {match['evidence']} {match['status']}{where}")
        if result["scope"] != "structure":
            count = sum(row["checked"] for row in result["quantities"])
            print(f"{result['quotes_recorded']} quotes recorded, {count} quantities compared")
        for item in result["review"]:
            print("REVIEW " + item)
        print(f"{result['sources']} sources, {result['claims']} claims, {len(result['review'])} review items")
    if result["review"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
