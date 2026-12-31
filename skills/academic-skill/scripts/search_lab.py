"""A small, reproducible lower-bound lab. Learners submit output, never executable code."""
import argparse
import json
from pathlib import Path

from forskningsdata import read_json


CASES = (
    ("empty", [], 0),
    ("singleton", [4], 4),
    ("below", [2, 4, 7], 1),
    ("above", [2, 4, 7], 9),
    ("between", [2, 4, 7], 5),
    ("left-edge", [-3, -3, 0, 1], -3),
    ("interior", [2, 4, 4, 4, 7, 9, 12], 4),
    ("right-edge", [1, 2, 5, 5], 5),
    ("constant", [2, 2, 2, 2, 2], 2),
    ("negative", [-9, -8, -2, -2, 10], -7),
)


def inspect_input(values, target):
    if type(target) is not int or not isinstance(values, list) or any(type(v) is not int for v in values):
        raise ValueError("Use an integer target and a list of integers")
    if any(a > b for a, b in zip(values, values[1:])):
        raise ValueError("Values must already be in nondecreasing order")


def search(values, target):
    """Compute an insertion index on a known-sorted, random-access sequence."""
    lo, hi = 0, len(values)
    steps = []
    while lo < hi:
        mid = lo + (hi - lo) // 2
        value = values[mid]
        step = dict(lo=lo, hi=hi, mid=mid, value=value)
        if value < target:
            lo = mid + 1
        else:
            hi = mid
        steps.append(dict(step, next_lo=lo, next_hi=hi))
    return dict(index=lo, probes=len(steps), steps=steps)


def trace(values, target):
    inspect_input(values, target)
    result = search(values, target)
    i = result["index"]
    return dict(values=values, target=target, found=i < len(values) and values[i] == target, **result)


def compare(size):
    if type(size) is not int or not 0 <= size <= 1_000_000:
        raise ValueError("Choose a size between 0 and 1000000")
    values = range(size)
    results = []
    for key, target in (("first", 0), ("middle", size // 2), ("past-end", size)):
        linear = 0
        for value in values:
            linear += 1
            if value >= target:
                break
        result = search(values, target)
        results.append(dict(case=key, target=target, index=result["index"],
                            linear_probes=linear, binary_probes=result["probes"]))
    return dict(n=size, values="range(n)", unit="element-to-target comparisons", cases=results)


def check(answers):
    """Verify the partition property independently of the binary implementation."""
    if not isinstance(answers, dict) or set(answers) != {key for key, _, _ in CASES}:
        raise ValueError("Supply an object with exactly one index per case ID")
    failures = []
    for key, values, target in CASES:
        i = answers[key]
        if type(i) is not int:
            raise ValueError(f"{key}: supply an integer index")
        if not 0 <= i <= len(values):
            reason = "index_out_of_range"
        elif i and values[i - 1] >= target:
            reason = "left_neighbor_not_smaller"
        elif i != len(values) and values[i] < target:
            reason = "right_partition_starts_too_low"
        else:
            continue
        failures.append(dict(id=key, reason=reason))
    return dict(passed=len(CASES) - len(failures), total=len(CASES), failures=failures)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(required=True, dest="mode")
    modes.add_parser("inputs", help="Print the cases without answers")
    modes.add_parser("check", help="Validate an ID-to-index JSON object").add_argument("answers", type=Path)
    example = modes.add_parser("trace", help="Explain one sorted example")
    example.add_argument("target", type=int)
    example.add_argument("values", nargs="*", type=int)
    modes.add_parser("compare", help="Count probes, excluding validation").add_argument("size", type=int)
    args = parser.parse_args()
    try:
        if args.mode == "check":
            result = check(read_json(args.answers))
        elif args.mode == "inputs":
            result = [dict(id=key, values=values, target=target) for key, values, target in CASES]
        elif args.mode == "compare":
            result = compare(args.size)
        else:
            result = trace(args.values, args.target)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2))
    return 1 if args.mode == "check" and result["failures"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
