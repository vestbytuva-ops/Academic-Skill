"""Check the arithmetic of reader-supplied scores in a weighted percentage rubric."""

import argparse
from decimal import Decimal
from fractions import Fraction
import json
from pathlib import Path

from forskningsdata import entries, read_json, record, text, unique_id


def percent(value, field, *, positive=False):
    if type(value) not in (int, Decimal) or not 0 <= value <= 100 or (positive and value == 0):
        qualifier = "greater than zero and at most 100" if positive else "between 0 and 100"
        raise ValueError(f"{field}: expected a percentage {qualifier}")
    if isinstance(value, Decimal) and value.quantize(Decimal("0.000001")) != value:
        raise ValueError(f"{field}: use at most six decimal places")
    return Fraction(value)


def summarize(plan):
    if set(record(plan, "Rubric")) != {"criteria"}:
        raise ValueError("Rubric: expected only criteria")
    seen = set()
    unresolved = []
    total_weight = known_weight = points = Fraction(0)
    for index, row in enumerate(entries(plan, "criteria", "Rubric"), 1):
        context = f"Criterion {index}"
        if set(record(row, context)) != {"id", "weight", "score", "basis"}:
            raise ValueError(f"{context}: expected id, weight, score and basis")
        identifier = unique_id(row, seen, context)
        seen.add(identifier)
        weight = percent(row["weight"], f"{context} weight", positive=True)
        basis = text(row, "basis", context)
        total_weight += weight
        if row["score"] is None:
            unresolved.append({"id": identifier, "weight": float(weight), "basis": basis})
            continue
        score = percent(row["score"], f"{context} score")
        points += weight * score / 100
        known_weight += weight
    if total_weight != 100:
        raise ValueError("Criterion weights must sum to exactly 100")
    return {
        "reviewed_weight": float(known_weight),
        "reviewed_points": float(points),
        "possible_total": [float(points), float(points + 100 - known_weight)],
        "weighted_score": float(points) if not unresolved else None,
        "unresolved": unresolved,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rubric", type=Path)
    args = parser.parse_args()
    try:
        result = summarize(read_json(args.rubric, parse_float=Decimal))
    except (OSError, ValueError, ArithmeticError) as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2, ensure_ascii=True))


if __name__ == "__main__":
    main()
