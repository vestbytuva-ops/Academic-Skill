"""Compare matching single-pass trial folders, or replay recorded artifact checks offline."""
import argparse
from datetime import date
from pathlib import Path
import re

if __package__:
    from . import office_trial, outcomes
else:
    import office_trial
    import outcomes

ARMS = ("control", "guided")


def compare(root, *, replay=False):
    catalog = outcomes.cases()
    conditions = outcomes.read(root / "conditions.json")
    outcomes.require_keys(conditions, ["date", "arms", "attempts_per_case", "external_paid_calls", "reviewer",
                                       "skill_commit", "skill_zip_sha256", "limitations"], "run conditions")
    if (type(conditions["attempts_per_case"]) is not int or conditions["attempts_per_case"] != 1 or
            type(conditions["external_paid_calls"]) is not int or conditions["external_paid_calls"] != 0):
        raise ValueError("This protocol allows one attempt per task and zero external paid calls")
    for field in ("date", "reviewer", "limitations"):
        if not isinstance(conditions[field], str) or not conditions[field].strip():
            raise ValueError(f"Missing {field}")
    if date.fromisoformat(conditions["date"]).isoformat() != conditions["date"]:
        raise ValueError("Expected YYYY-MM-DD")
    for name, length in (("skill_commit", 40), ("skill_zip_sha256", 64)):
        if not re.fullmatch(f"[0-9a-f]{{{length}}}", conditions[name]):
            raise ValueError(f"Expected {name}")
    arms = conditions["arms"]
    outcomes.require_keys(arms, ARMS, "arms")
    for arm in arms.values():
        outcomes.require_keys(arm, ["host", "version", "model", "tools"], "arm conditions")
        if not all(isinstance(v, str) and v.strip() for v in arm.values()):
            raise ValueError("Describe the host, version, model and permitted tools")
    if arms["control"] != arms["guided"]:
        raise ValueError("Host, version, model and permitted tools must match")
    scores = {}
    for name in ARMS:
        folder = root / name
        answers = outcomes.read(folder / "answers.json")
        review = outcomes.read(folder / "review.json")
        if replay:
            probe = outcomes.read(folder / "inspection.json")
        else:
            probe = office_trial.inspect(folder)
        scores[name] = outcomes.score(catalog, answers, review, probe)
    change = {}
    for key in catalog:
        a, b = (scores[arm]["results"][key] for arm in ARMS)
        change[key] = {"gained": sorted(set(a["failed"]) - set(b["failed"])),
                       "lost": sorted(set(b["failed"]) - set(a["failed"])),
                       "case_delta": int(b["passed"]) - int(a["passed"])}
    return {"conditions_sha256": outcomes.digest(conditions), "suite_sha256": outcomes.digest(catalog),
            "evidence": "recorded inspection" if replay else "local inspection", "scores": scores, "changes": change}


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("trial", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--replay", action="store_true", help="Read inspection.json instead of actual Office files")
    args = parser.parse_args()
    try:
        data = compare(args.trial, replay=args.replay)
        outcomes.save(args.output, data)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))
    for name, score in data["scores"].items():
        print(name, f"{score['cases_passed']}/{score['cases_total']} cases",
              f"{score['criteria_met']}/{score['criteria_total']} criteria", data["evidence"])


if __name__ == "__main__":
    main()
