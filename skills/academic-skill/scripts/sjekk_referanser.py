"""Check CSL JSON reference IDs and flag possible duplicates without network access."""

import argparse
from collections import defaultdict
import json
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit

from forskningsdata import read_json, record


DOI_URL = re.compile(r"^https?://(?:dx\.)?doi\.org/", re.IGNORECASE)
DOI = re.compile(r"10\.[0-9]{4,9}/\S+")


def doi_key(value):
    """Produce a comparison key only. Never rewrite the supplied identifier."""
    if not isinstance(value, str):
        return None
    value = value.strip()
    if DOI_URL.match(value):
        value = unquote(urlsplit(value).path[1:])
    else:
        value = re.sub(r"^doi:\s*", "", value, flags=re.IGNORECASE)
    return value.lower() if DOI.fullmatch(value) else None


def reference_id(value, context):
    if type(value) is int:
        return str(value)
    if not isinstance(value, str) or not value or value.strip() != value:
        raise ValueError(f"{context}: expected an ID without surrounding whitespace")
    return value


def audit(references):
    if not isinstance(references, list):
        raise ValueError("Expected a CSL JSON array")
    ids = defaultdict(list)
    dois = defaultdict(list)
    review = []
    for index, item in enumerate(references, 1):
        context = f"Reference {index}"
        entry = record(item, context)
        key = reference_id(entry.get("id"), context)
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
    if not references:
        review.append("Empty reference list")
    return {"entries": len(references), "unique_ids": len(ids), "review": review}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("references", type=Path, help="CSL JSON array, for example from Zotero or Pandoc")
    args = parser.parse_args()
    try:
        result = audit(read_json(args.references))
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2, ensure_ascii=False))
    if result["review"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
