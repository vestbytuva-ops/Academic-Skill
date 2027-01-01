"""Bound change in a binary outcome for a closed cohort with complete baseline counts."""

import argparse
import json


def compare(cohort, baseline_yes, respondents, follow_up_yes):
    """Keep the original denominator while varying all unobserved follow-up responses."""
    counts = (cohort, baseline_yes, respondents, follow_up_yes)
    if any(type(value) is not int for value in counts):
        raise ValueError("Use integer counts")
    if cohort <= 0 or not 0 <= baseline_yes <= cohort:
        raise ValueError("Provide a positive cohort size and a valid baseline count")
    if not 0 <= follow_up_yes <= respondents <= cohort:
        raise ValueError("Expected 0 <= follow-up yes <= respondents <= original cohort")

    missing = cohort - respondents
    lowest = follow_up_yes
    highest = follow_up_yes + missing
    gap = baseline_yes - follow_up_yes
    return {
        "cohort": cohort,
        "baseline_yes": baseline_yes,
        "respondents": respondents,
        "follow_up_yes": follow_up_yes,
        "missing": missing,
        "follow_up_yes_range": [lowest, highest],
        "change_percentage_points": [100 * (count - baseline_yes) / cohort for count in (lowest, highest)],
        "possible_directions": [
            direction for direction, possible in (
                ("decrease", lowest < baseline_yes),
                ("unchanged", lowest <= baseline_yes <= highest),
                ("increase", highest > baseline_yes),
            ) if possible
        ],
        "missing_yes_for_tie": gap if 0 <= gap <= missing else None,
        "minimum_missing_yes_for_increase": max(0, gap + 1) if highest > baseline_yes else None,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cohort", required=True, type=int, help="All eligible people assessed at baseline")
    parser.add_argument("--baseline-yes", required=True, type=int)
    parser.add_argument("--respondents", required=True, type=int, help="Original participants assessed again")
    parser.add_argument("--follow-up-yes", required=True, type=int)
    args = parser.parse_args()
    try:
        result = compare(**vars(args))
    except ValueError as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
