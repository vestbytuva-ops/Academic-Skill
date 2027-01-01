"""Describe selected numeric CSV columns locally, retaining missing-value counts."""

import argparse
import csv
import json
import math
import re
from decimal import Decimal, InvalidOperation
from pathlib import Path
from statistics import mean, median, quantiles, stdev

DELIMITERS = {"comma": ",", "semicolon": ";", "tab": "\t"}
NUMBER = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[Ee][+-]?[0-9]+)?")


def measurement(raw, decimal, context):
    value = raw.replace(decimal, ".")
    if (decimal == "," and "." in raw) or not NUMBER.fullmatch(value):
        raise ValueError(f"{context}: expected a number with decimal mark {decimal!r}")
    try:
        number = Decimal(value)
    except InvalidOperation:
        raise ValueError(f"{context}: invalid number") from None
    # JSON consumers typically read numbers as doubles. Distinct measurements
    # must not collapse to identical extrema while the sample SD remains nonzero.
    approximate = float(number)
    if not math.isfinite(approximate) or Decimal(format(approximate, ".15g")) != number:
        raise ValueError(f"{context}: cannot preserve precision. Rescale or use at most 15 significant digits.")
    return number if number else Decimal(0)


def summarize(values):
    observed = [value for value in values if value is not None]
    n = len(observed)
    q1, _, q3 = quantiles(observed, n=4, method="inclusive") if n >= 2 else (None, None, None)
    return {
        "n": n, "missing": len(values) - n,
        "min": min(observed, default=None), "q1": q1,
        "median": median(observed) if n else None, "q3": q3, "max": max(observed, default=None),
        "mean": mean(observed) if n else None, "sample_sd": stdev(observed) if n >= 2 else None,
    }


def paired_summary(values):
    before, after = values
    changes = []
    before_only = after_only = neither = 0
    for first, last in zip(values[before], values[after], strict=True):
        if first is not None and last is not None:
            changes.append(last - first)
        else:
            changes.append(None)
            if first is not None:
                before_only += 1
            elif last is not None:
                after_only += 1
            else:
                neither += 1
    return {
        "before": before, "after": after, "before_only": before_only,
        "after_only": after_only, "neither": neither, "after_minus_before": summarize(changes),
    }


def change_bounds(values, bounds):
    """Bound the mean over all rows by varying only missing scores."""
    before, after = values.values()
    low, high = bounds

    def endpoint(missing_before, missing_after):
        return mean(
            (last if last is not None else missing_after) - (first if first is not None else missing_before)
            for first, last in zip(before, after, strict=True)
        )

    return {
        "scale_min": low, "scale_max": high, "n": len(before),
        "lower": endpoint(high, low), "upper": endpoint(low, high),
    }


def group_summary(values, paired, bounds=None):
    result = {"rows": len(next(iter(values.values()))),
              "columns": {name: summarize(items) for name, items in values.items()}}
    if paired:
        result["pairs"] = paired_summary(values)
        if bounds is not None:
            result["pairs"]["all_rows_mean_change_bounds"] = change_bounds(values, bounds)
    return result


def describe(handle, columns, *, delimiter=",", decimal=".", missing=(), id_column=None, paired=False,
             by=None, bounds=None):
    if bounds is not None:
        if not paired:
            raise ValueError("--bounds requires --paired")
        if len(bounds) != 2 or not bounds[0] < bounds[1]:
            raise ValueError("--bounds requires a minimum below the maximum")
    if paired and (not id_column or len(columns) != 2):
        raise ValueError("Paired data require --id and exactly two measurements per row")
    reader = csv.reader(handle, delimiter=delimiter, strict=True)
    header = [name.strip() for name in next(reader, [])]
    if not header or not all(header) or len(set(header)) != len(header):
        raise ValueError("Expected a header with unique non-empty column names")
    requested = [*columns, *(field for field in (id_column, by) if field is not None)]
    if not columns or len(set(requested)) != len(requested):
        raise ValueError("Select distinct columns")
    if any(name not in header for name in requested):
        raise ValueError("Requested column missing from header")

    missing_codes = {"", *(code.strip() for code in missing)}
    groups = {}
    seen = set()
    count = 0
    for row in reader:
        if not row:
            continue
        context = f"Line {reader.line_num}"
        if len(row) != len(header):
            raise ValueError(f"{context}: expected {len(header)} fields, got {len(row)}")
        cells = dict(zip(header, (cell.strip() for cell in row), strict=True))
        if id_column is not None:
            key = cells[id_column]
            if key in missing_codes or key in seen:
                raise ValueError(f"{context}: missing or duplicate row ID")
            seen.add(key)
        label = cells[by] if by is not None else None
        if label in missing_codes:
            label = None
        if label not in groups:
            groups[label] = {name: [] for name in columns}
        for name in columns:
            raw = cells[name]
            number = None if raw in missing_codes else measurement(raw, decimal, f"{context}, {name}")
            if bounds is not None and number is not None and not bounds[0] <= number <= bounds[1]:
                raise ValueError(f"{context}, {name}: measurement outside --bounds")
            groups[label][name].append(number)
        count += 1
    if not count:
        raise ValueError("Expected at least one data row")
    if by is None:
        return group_summary(groups[None], paired, bounds)
    return {
        "rows": count, "by": by,
        "groups": [{"label": label, **group_summary(values, paired, bounds)} for label, values in groups.items()],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--columns", nargs="+", metavar="NAME", help="Numeric columns to summarize")
    mode.add_argument("--paired", nargs=2, metavar=("BEFORE", "AFTER"),
                      help="Also summarize within-row changes for complete pairs. Requires --id.")
    parser.add_argument("--bounds", nargs=2, metavar=("MIN", "MAX"),
                        help="Bound mean change across all rows using the known paired score range.")
    parser.add_argument("--id", dest="id_column", help="Check for one row per non-empty identifier")
    parser.add_argument("--by", help="Group summaries by this column. Group labels appear in the output.")
    parser.add_argument("--delimiter", choices=DELIMITERS, default="comma")
    parser.add_argument("--decimal", choices=(".", ","), default=".")
    parser.add_argument("--missing", action="append", default=[],
                        help="Extra missing code, repeatable. Blanks always count.")
    args = parser.parse_args()
    try:
        bounds = None
        if args.bounds:
            bounds = tuple(measurement(raw, args.decimal, "--bounds") for raw in args.bounds)
        with args.csv.open(encoding="utf-8-sig", newline="") as handle:
            result = describe(handle, args.paired or args.columns, delimiter=DELIMITERS[args.delimiter],
                              decimal=args.decimal, missing=args.missing, id_column=args.id_column,
                              paired=args.paired is not None, by=args.by, bounds=bounds)
        print(json.dumps(result, indent=2, ensure_ascii=False, default=float, allow_nan=False))
    except (OSError, csv.Error, ValueError, ArithmeticError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
