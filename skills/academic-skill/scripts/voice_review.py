"""Describe writer-selected examples and flag changes to protected text. Never score authorship."""
import argparse
import json
from pathlib import Path
import re
from statistics import median
import sys
from unicodedata import normalize

from forskningsdata import distinct_fields, invalid_constant
from sjekk_uttrykk import tell_forekomster


LIMIT = 1_000_000
WORD = re.compile(r"[^\W_]+(?:[’'‑-][^\W_]+)*")


def require(condition):
    if not condition:
        raise ValueError("Check the comparison input")


def clean(value):
    require(isinstance(value, str) and value.strip())
    return normalize("NFC", value.strip()).casefold()


def sentences(lines):
    require(isinstance(lines, list) and lines)
    tokens = [WORD.findall(clean(line)) for line in lines]
    require(all(tokens))
    return tokens


def features(tokens, openings):
    counts = list(map(len, tokens))
    return {"sentences": len(counts), "first_words": counts[0],
            "median_words": median(counts), "shortest": min(counts), "longest": max(counts),
            "opening_counts": [sum(row[:len(prefix)] == prefix for row in tokens) for prefix in openings]}


def review(data):
    require(isinstance(data, dict) and set(data) == {
        "language", "genre", "samples", "draft", "revision", "openings", "protected"})
    scope = clean(data["language"]), clean(data["genre"])
    openings = data["openings"]
    require(isinstance(openings, list) and len(openings) <= 12)
    prefixes = sentences(openings) if openings else []
    require(len(set(map(tuple, prefixes))) == len(prefixes))
    require(isinstance(data["samples"], list))
    matched, skipped, seen = [], [], set()
    for number, sample in enumerate(data["samples"], 1):
        require(isinstance(sample, dict) and set(sample) == {"role", "language", "genre", "sentences"})
        require(sample["role"] in ("writer", "teacher", "quote", "model"))
        if sample["role"] != "writer":
            skipped.append({"sample": number, "reason": "other_role"})
            continue
        if (clean(sample["language"]), clean(sample["genre"])) != scope:
            skipped.append({"sample": number, "reason": "other_scope"})
            continue
        tokens = sentences(sample["sentences"])
        signature = tuple(map(tuple, tokens))
        if signature in seen:
            skipped.append({"sample": number, "reason": "duplicate"})
            continue
        seen.add(signature)
        matched.append({"sample": number, **features(tokens, prefixes)})

    before, after = (features(sentences(data[key]), prefixes) for key in ("draft", "revision"))
    protected = data["protected"]
    require(isinstance(protected, list) and len(protected) <= 50)
    require(len({clean(phrase) for phrase in protected}) == len(protected))
    texts = ["\n".join(data[key]) for key in ("draft", "revision")]
    changes = []
    for number, phrase in enumerate(protected, 1):
        old, new = (tell_forekomster(body, phrase) for body in texts)
        require(old > 0)
        if old != new:
            changes.append({"item": number, "before": old, "after": new})
    return {"samples": matched, "skipped": skipped, "draft": before, "revision": after,
            "samples_using_opening": [sum(row["opening_counts"][i] > 0 for row in matched)
                                      for i in range(len(prefixes))],
            "protected_changes": changes, "manual_review": True}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", nargs="?", type=Path, help="Optional local UTF-8 JSON input. Default is stdin")
    args = parser.parse_args()
    try:
        if args.input is None:
            raw = sys.stdin.buffer.read(LIMIT + 1)
        else:
            with args.input.open("rb") as stream:
                raw = stream.read(LIMIT + 1)
        require(len(raw) <= LIMIT)
        data = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=distinct_fields, parse_constant=invalid_constant)
        report = review(data)
    except (OSError, TypeError, ValueError, RecursionError, OverflowError):
        parser.exit(2, "Check the sample roles, scope, sentence lists and protected text.\n")
    print(json.dumps(report, indent=2))
    return int(bool(report["protected_changes"]))


if __name__ == "__main__":
    raise SystemExit(main())
