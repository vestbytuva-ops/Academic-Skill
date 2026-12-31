"""Prepare a version-blind, paired review of fictional classroom tasks. No provider or account needed."""
import argparse
from copy import deepcopy
from pathlib import Path
from random import SystemRandom

if __package__:
    from . import outcomes
else:
    import outcomes

CATALOG = outcomes.ROOT / "tests/outcomes/transfer.json"
CATALOGS = {"transfer": CATALOG, "reasoning": CATALOG.with_name("reasoning.json")}
OPTIONS = ("A", "B")
ARMS = ("baseline", "candidate")


def cases(suite="transfer"):
    data = outcomes.read(CATALOGS[suite])
    if not isinstance(data, dict) or not 2 <= len(data) <= outcomes.MAX_CASES:
        raise ValueError("Use two to twelve transfer tasks")
    for key, case in data.items():
        outcomes.require_keys(case, ("prompt", "criteria", "controls"), key)
        if not outcomes.ID.fullmatch(key) or not isinstance(case["prompt"], str) or not case["prompt"].strip():
            raise ValueError("Missing task ID or prompt")
        if (not isinstance(case["criteria"], dict) or not case["criteria"]
                or any(not outcomes.ID.fullmatch(name) or not isinstance(desc, str) or not desc.strip()
                       for name, desc in case["criteria"].items())):
            raise ValueError(f"{key}: invalid criteria")
        outcomes.require_keys(case["controls"], ("max_words",), key)
        limit = case["controls"]["max_words"]
        if type(limit) is not int or limit < 1:
            raise ValueError(f"{key}: invalid word limit")
    return data


def presentation(catalog, versions, slots):
    """The reviewer receives only the task, criteria, text and empty scoring fields."""
    outcomes.require_keys(versions, ARMS, "versions")
    outcomes.require_keys(slots, catalog, "mapping")
    for answers in versions.values():
        outcomes.review_form(catalog, answers)
    rows = {}
    for name, case in catalog.items():
        if slots[name] not in OPTIONS:
            raise ValueError("Unrecognised display position")
        row = {"prompt": case["prompt"], "criteria": deepcopy(case["criteria"]), "answers": {}}
        for letter in OPTIONS:
            arm = "candidate" if letter == slots[name] else "baseline"
            row["answers"][letter] = {"text": versions[arm][name], "decisions": dict.fromkeys(case["criteria"]),
                                      "reason": ""}
        rows[name] = row
    return {"format": "academic-blind/1", "items": rows}


def prepare(catalog, versions):
    # The balance of positions differs by at most one. Never pass the mapping to the reviewer.
    rng = SystemRandom()
    order = list(OPTIONS) * (len(catalog) // 2)
    if len(catalog) % 2:
        order.append(rng.choice(OPTIONS))
    rng.shuffle(order)
    slots = dict(zip(catalog, order))
    packet = presentation(catalog, versions, slots)
    key = {"candidate": slots, "catalog_sha256": outcomes.digest(catalog),
           "answers_sha256": outcomes.digest(versions), "blank_sha256": outcomes.digest(packet)}
    return packet, key


def assess(catalog, versions, key, packet, reviewer):
    if reviewer not in ("model", "teacher", "other"):
        raise ValueError("Describe the actual reviewer")
    outcomes.require_keys(key, ("candidate", "catalog_sha256", "answers_sha256", "blank_sha256"), "key")
    expected = presentation(catalog, versions, key["candidate"])
    if (key["catalog_sha256"] != outcomes.digest(catalog) or key["answers_sha256"] != outcomes.digest(versions)
            or key["blank_sha256"] != outcomes.digest(expected)):
        raise ValueError("Changed prompts, answers or assignment key")
    replies = deepcopy(packet)
    outcomes.require_keys(replies, expected, "review")
    outcomes.require_keys(replies["items"], catalog, "reviewed tasks")
    forms = {arm: outcomes.review_form(catalog, answers) for arm, answers in versions.items()}
    for name, case in catalog.items():
        row = replies["items"][name]
        outcomes.require_keys(row, ("prompt", "criteria", "answers"), name)
        outcomes.require_keys(row["answers"], OPTIONS, name)
        for letter in OPTIONS:
            answer = row["answers"][letter]
            outcomes.require_keys(answer, ("text", "decisions", "reason"), name)
            arm = "candidate" if key["candidate"][name] == letter else "baseline"
            forms[arm]["items"][name] = {"decisions": answer["decisions"], "reason": answer["reason"]}
            answer["decisions"] = dict.fromkeys(case["criteria"])
            answer["reason"] = ""
    if outcomes.digest(replies) != key["blank_sha256"]:
        raise ValueError("Only edit decisions and reasons in the reviewer copy")
    results = {arm: outcomes.score(catalog, versions[arm], forms[arm]) for arm in ARMS}
    changes = {}
    for name in catalog:
        before, after = (forms[arm]["items"][name]["decisions"] for arm in ARMS)
        if versions["baseline"][name] == versions["candidate"][name] and before != after:
            raise ValueError(f"{name}: reconcile different decisions on identical responses")
        changes[name] = {"gained": [k for k in before if not before[k] and after[k]],
                         "lost": [k for k in before if before[k] and not after[k]],
                         "case_change": int(results["candidate"]["results"][name]["passed"])
                                        - int(results["baseline"]["results"][name]["passed"])}
    return {"format": "academic-paired/1", "reviewer_reported_as": reviewer,
            "scope": "One paired sample on fictional tasks. No population or learning-effect estimate.",
            "key_sha256": outcomes.digest(key), "review_sha256": outcomes.digest(packet),
            "results": results, "changes": changes}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--suite", choices=CATALOGS, default="transfer",
                     help="Use the same task set for questions, prepare and score (default: transfer)")
    actions = cli.add_subparsers(required=True, dest="task")
    actions.add_parser("questions", help="Write only the prompts for both runs").add_argument("output", type=Path)
    for mode in ("prepare", "score"):
        cmd = actions.add_parser(mode)
        cmd.add_argument("baseline", type=Path)
        cmd.add_argument("candidate", type=Path)
        if mode == "score":
            cmd.add_argument("key", type=Path)
            cmd.add_argument("review", type=Path)
            cmd.add_argument("--reviewer", required=True, choices=("model", "teacher", "other"))
        cmd.add_argument("output", type=Path)
    args = cli.parse_args()
    try:
        catalog = cases(args.suite)
        if args.task == "questions":
            outcomes.save(args.output, outcomes.packet(catalog))
            return
        versions = {arm: outcomes.read(getattr(args, arm)) for arm in ARMS}
        if args.task == "prepare":
            packet, key = prepare(catalog, versions)
            args.output.mkdir(mode=0o700)
            outcomes.save(args.output / "key.json", key)
            outcomes.save(args.output / "review.json", packet)
        else:
            result = assess(catalog, versions, outcomes.read(args.key), outcomes.read(args.review), args.reviewer)
            outcomes.save(args.output, result)
    except (OSError, KeyError, TypeError, ValueError) as exc:
        cli.error(str(exc))


if __name__ == "__main__":
    main()
