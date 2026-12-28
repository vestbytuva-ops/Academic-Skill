"""Check CSL JSON references and optionally preview citations or export a Word bibliography."""

import argparse
import json
import os
import re
import sys
from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import unquote, urlsplit

from forskningsdata import read_json, record

DOI_URL = re.compile(r"^https?://(?:dx\.)?doi\.org/", re.IGNORECASE)
DOI = re.compile(r"10\.[0-9]{4,9}/\S+")


def doi_key(value):
    """Produce a comparison key only. Never rewrite the supplied identifier."""
    if not isinstance(value, str):
        return None
    value = value.strip()
    if not value.isprintable():
        return None
    if DOI_URL.match(value):
        try:
            value = unquote(urlsplit(value).path[1:], errors="strict")
        except UnicodeDecodeError:
            return None
    else:
        value = re.sub(r"^doi:\s*", "", value, flags=re.IGNORECASE)
    return value.lower() if value.isprintable() and DOI.fullmatch(value) else None


def reference_id(value, context):
    if type(value) is int:
        return str(value)
    if not isinstance(value, str) or not value or value.strip() != value:
        raise ValueError(f"{context}: expected an ID without surrounding whitespace")
    return value


def cite_groups(node):
    """Walk Pandoc inlines and blocks. Plain text, code and email addresses are not citations."""
    if isinstance(node, list):
        for child in node:
            yield from cite_groups(child)
    elif isinstance(node, dict):
        if node.get("t") == "Cite":
            content = node.get("c")
            if (not isinstance(content, list) or len(content) != 2 or
                    not isinstance(content[0], list) or not content[0]):
                raise ValueError("Malformed Pandoc Cite")
            for citation in content[0]:
                reference_id(record(citation, "Cite").get("citationId"), "Citation")
            yield content[0]
        else:
            for child in node.values():
                yield from cite_groups(child)


def cite_keys(node):
    for group in cite_groups(node):
        for citation in group:
            yield str(citation["citationId"])


def placed_groups(document):
    """Use the same traversal for coverage, numbering and style previews."""
    for name, item in document["meta"].items():
        if name != "nocite":
            for group in cite_groups(item):
                yield f"meta.{name}", group
    for index, block in enumerate(document["blocks"], 1):
        for group in cite_groups(record(block, f"Block {index}")):
            yield f"block {index}", group


def compare_document(document, ids):
    doc = record(document, "Pandoc document")
    meta = record(doc.get("meta"), "Pandoc metadata")
    if not isinstance(doc.get("blocks"), list) or not isinstance(doc.get("pandoc-api-version"), list):
        raise ValueError("Expected Pandoc JSON before citation processing")
    if "references" in meta:
        raise ValueError("Export embedded references to the CSL JSON list before checking a document without them")

    used = defaultdict(list)
    for location, group in placed_groups(doc):
        for citation in group:
            used[str(citation["citationId"])].append(location)

    nocite = set(cite_keys(meta.get("nocite")))
    missing = {key: positions for key, positions in used.items() if key not in ids}
    for key in sorted(nocite - {"*"} - ids):
        missing.setdefault(key, []).append("meta.nocite")
    unused = set() if "*" in nocite else ids - used.keys() - nocite
    return {
        "citation_count": sum(map(len, used.values())),
        "cited_ids": len(used),
        "nocite": sorted(nocite),
        "missing": missing,
        "unused": sorted(unused),
    }


def audit(references, document=None, *, only=()):
    if not isinstance(references, list):
        raise ValueError("Expected a CSL JSON array")
    ids = defaultdict(list)
    dois = defaultdict(list)
    selected = set(only)
    review = []
    for index, item in enumerate(references, 1):
        context = f"Reference {index}"
        entry = record(item, context)
        key = reference_id(entry.get("id"), context)
        if selected and key not in selected:
            continue
        ids[key].append(index)
        if "DOI" in entry:
            doi = doi_key(entry["DOI"])
            if doi is None:
                review.append(f"{context}: check DOI format")
            else:
                dois[doi].append(index)

    for label, groups in (("ID", ids), ("DOI", dois)):
        for occurrences in groups.values():
            if len(occurrences) > 1:
                review.append(f"Repeated {label} in entries {', '.join(map(str, occurrences))}")
    if selected - ids.keys():
        raise ValueError("Requested ID not found in CSL JSON")
    if not ids:
        review.append("Empty reference list")
    result = {"entries": sum(map(len, ids.values())), "unique_ids": len(ids), "review": review}
    if document is not None:
        comparison = compare_document(document, set(ids))
        result.update(comparison)
        if not comparison["citation_count"]:
            review.append("No citation nodes found. Check input format and document coverage.")
        if comparison["missing"]:
            review.append("Citation IDs absent from reference list")
        if comparison["unused"]:
            review.append("Reference IDs not used in this document")
    return result


def write_bibliography(path, output, report, *, paper_size=None):
    """Finish the entire Word file before making a new path visible to the caller."""
    try:
        from litteraturliste_docx import build
    except ImportError:
        raise ValueError("Install python-docx >= 1.2 for Word export") from None
    content = build(output, report, paper_size=paper_size)
    with TemporaryDirectory(dir=path.parent) as folder:
        staged = Path(folder) / "bibliography.docx"
        staged.write_bytes(content)
        if os.name == "nt":
            os.rename(staged, path)
        else:
            os.link(staged, path)


def main():
    import referansestil
    import stilvisning

    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("references", type=Path, help="CSL JSON array, for example from Zotero or Pandoc")
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--document", type=Path, help="Compare IDs with a Pandoc JSON document before citeproc")
    source.add_argument("--markdown", type=Path, help="Read citation groups from UTF-8 Pandoc Markdown")
    parser.add_argument("--style", choices=tuple(referansestil.STYLES), help="Check CSL fields before formatting")
    parser.add_argument("--preview", action="store_true", help="Render selected references locally with Pandoc")
    parser.add_argument("--bibliography-out", type=Path, metavar="NEW.docx",
                        help="Save an editable Word list in a new file (includes --preview)")
    parser.add_argument("--language", choices=tuple(stilvisning.LANGUAGES),
                        help="Citation and Word bibliography locale (legacy default nb)")
    parser.add_argument("--paper-size", choices=("a4", "letter"),
                        help="Override the Word page size independently of the citation language")
    args = parser.parse_args()
    if args.bibliography_out:
        if args.bibliography_out.suffix.lower() != ".docx" or os.path.lexists(args.bibliography_out):
            parser.error("--bibliography-out requires a new .docx file")
        args.preview = True
    if args.preview and not args.style:
        parser.error("--preview or --bibliography-out requires --style")
    if args.language and not args.preview:
        parser.error("--language requires --preview or --bibliography-out")
    if args.paper_size and not args.bibliography_out:
        parser.error("--paper-size requires --bibliography-out")
    try:
        doc = None
        if args.markdown:
            doc = stilvisning.read_markdown(args.markdown)
        elif args.document:
            doc = record(read_json(args.document), "Pandoc document")
        items = read_json(args.references)
        result = referansestil.inspect(items, args.style, doc) if args.style else audit(items, doc)
        if args.preview:
            output = stilvisning.add_preview(items, doc, result, args.language or "nb")
            if args.bibliography_out:
                if output is not None:
                    write_bibliography(args.bibliography_out, output, result, paper_size=args.paper_size)
                result["bibliography_written"] = output is not None
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    # A legacy console can reject localized punctuation after the Word file was written.
    ascii_only = (sys.stdout.encoding or "").lower() != "utf-8"
    print(json.dumps(result, indent=2, ensure_ascii=ascii_only))
    if result["review"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
