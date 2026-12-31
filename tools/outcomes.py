"""Prepare blinded prompts for manual, capped outcome evaluations. No provider calls."""
import argparse
import hashlib
import json
from pathlib import Path
import re

if __package__:
    from . import office_trial
else:
    import office_trial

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


def require_keys(data, expected, label):
    if not isinstance(data, dict) or set(data) != set(expected):
        raise ValueError(f"{label}: expected exactly {sorted(expected)}")


def review_form(catalog, answers):
    """Freeze both the material shown to a reviewer and the criteria used."""
    require_keys(answers, catalog, "answers")
    items = {}
    for key, case in catalog.items():
        answer = answers[key]
        if not isinstance(answer, str) or not answer.strip():
            raise ValueError(f"{key}: supply the actual answer or a documented failure")
        items[key] = {"decisions": dict.fromkeys(case["criteria"]), "reason": ""}
    return {
        "prompt_sha256": packet(catalog)["prompt_sha256"],
        "criteria_sha256": digest(catalog),
        "answers_sha256": digest(answers),
        "items": items,
    }


def validate_artifacts(report):
    require_keys(report, office_trial.NAMES, "Office inspection")
    passed = True
    for name, item in report.items():
        checks = item["checks"]
        if checks == {"readable": False} or checks == {"measurements": False}:
            passed = False
            continue
        expected = (["editable_text", "observed_summary_numbers"] if name.endswith(".docx")
                    else ["measurements", "average_cache", "count_cache", "linked_chart"])
        require_keys(checks, expected, "Inspection checks")
        if not re.fullmatch("[0-9a-f]{64}", item["sha256"]) or not all(v is True for v in checks.values()):
            passed = False
    return passed


def score(catalog, answers, review, artifacts=None):
    """Score recorded decisions with independent hard limits. Never infer truth from keywords."""
    expected = review_form(catalog, answers)
    require_keys(review, expected, "review")
    for field in ("prompt_sha256", "criteria_sha256", "answers_sha256"):
        if review[field] != expected[field]:
            raise ValueError(f"Review does not match {field}")
    require_keys(review["items"], catalog, "review items")
    result = {}
    for key, case in catalog.items():
        record = review["items"][key]
        require_keys(record, ["decisions", "reason"], key)
        marks = record["decisions"]
        require_keys(marks, case["criteria"], key)
        if not all(type(value) is bool for value in marks.values()):
            raise ValueError(f"{key}: review each criterion as true or false")
        if not isinstance(record["reason"], str) or not record["reason"].strip():
            raise ValueError(f"{key}: explain the decisions against observable details")
        failed = [name for name, passed in marks.items() if not passed]
        controls = case.get("controls", {})
        checks = {}
        if controls.get("office"):
            checks["office_probe"] = artifacts is not None and validate_artifacts(artifacts)
        if "max_words" in controls:
            words = len(answers[key].split())
            checks["word_limit"] = words <= controls["max_words"]
        result[key] = {
            "met": sum(marks.values()), "total": len(marks), "failed": failed, "checks": checks,
            "passed": not failed and all(checks.values()),
        }
    return {
        "cases_passed": sum(row["passed"] for row in result.values()),
        "cases_total": len(result),
        "criteria_met": sum(row["met"] for row in result.values()),
        "criteria_total": sum(row["total"] for row in result.values()),
        "results": result, "artifacts": artifacts,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("output", type=Path, help="New local JSON packet, review form or score")
    parser.add_argument("--answers", type=Path, help="Prepare a blank review for an ID-to-answer JSON file")
    parser.add_argument("--review", type=Path, help="Score a completed review alongside --answers")
    parser.add_argument("--artifacts", type=Path, help="Inspect the local Office files when scoring a review")
    args = parser.parse_args()
    if args.artifacts and not args.review:
        parser.error("--artifacts requires --review")
    if args.review and not args.answers:
        parser.error("--review requires --answers")
    try:
        catalog = cases()
        if args.review:
            probe = office_trial.inspect(args.artifacts) if args.artifacts else None
            data = score(catalog, read(args.answers), read(args.review), probe)
        elif args.answers:
            data = review_form(catalog, read(args.answers))
        else:
            data = packet(catalog)
        save(args.output, data)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))
    print(f"Processed {len(catalog)} prompts locally. No model calls.")


if __name__ == "__main__":
    main()
