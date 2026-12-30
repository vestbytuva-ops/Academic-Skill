"""Prepare blinded prompts for manual, capped outcome evaluations. No provider calls."""
import argparse
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
SUITE = ROOT / "tests/outcomes/cases.json"
MAX_CASES = 12
ID = re.compile(r"[a-z][a-z0-9_-]*")


def unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON field")
        result[key] = value
    return result


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_fields)


def digest(value):
    canonical = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def save(path, data):
    with path.open("x", encoding="utf-8", newline="\n") as handle:
        json.dump(data, handle, ensure_ascii=False, indent=2, allow_nan=False)
        handle.write("\n")


def cases(spec=None):
    """Resolve source prompts without copying expectations into the participant packet."""
    exercises = read(ROOT / "skills/academic-skill/evals/evals.json")["evals"]
    workflows = read(ROOT / "tests/workflows.json")
    sources = {"evals": exercises, "explicit": workflows["explicit"], "selection": workflows["selection"]}
    result = {}
    for case in read(SUITE) if spec is None else spec:
        key = case["id"]
        if not ID.fullmatch(key) or key in result:
            raise ValueError("Invalid or duplicate outcome ID")
        number = case["number"]
        rows = sources.get(case["source"], [])
        if type(number) is not int or not 1 <= number <= len(rows):
            raise ValueError(f"{key}: invalid source entry")
        raw = rows[number - 1]
        if raw.get("id", number) != number or raw.get("files"):
            raise ValueError(f"{key}: use a stable, self-contained prompt")
        criteria = case["criteria"]
        if not criteria or any(not ID.fullmatch(k) or not v.strip() for k, v in criteria.items()):
            raise ValueError(f"{key}: expected observable criteria")
        prompt = (raw["prompt"] + " " + case.get("supplement", "")).strip()
        result[key] = {**case, "prompt": prompt}
    if not 1 <= len(result) <= MAX_CASES:
        raise ValueError("Expected 1 to 12 prompts in one run")
    return result


def packet(catalog):
    questions = [{"id": name, "prompt": case["prompt"]} for name, case in catalog.items()]
    return {"prompt_sha256": digest(questions), "cases": questions}


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("output", type=Path, help="New local JSON file containing only prompts and their IDs")
    args = parser.parse_args()
    try:
        data = packet(cases())
        save(args.output, data)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))
    print(f"Prepared {len(data['cases'])} prompts locally. No model calls.")


if __name__ == "__main__":
    main()
