"""Optional comparison of CSV summaries with NumPy, outside the installed skill."""

import sys
from io import StringIO
from math import isclose
from pathlib import Path

import numpy as np

SKILL = Path(__file__).resolve().parents[1] / "skills/academic-skill"
sys.path.insert(0, str(SKILL / "scripts"))
import beskriv_data  # noqa: E402

SEED = 20261216
TABLES = 250


def expected(values):
    observed = values[~np.isnan(values)]
    n = len(observed)
    return {
        "n": n, "missing": len(values) - n,
        "min": np.min(observed) if n else None,
        "q1": np.quantile(observed, 0.25) if n > 1 else None,
        "median": np.median(observed) if n else None,
        "q3": np.quantile(observed, 0.75) if n > 1 else None,
        "max": np.max(observed) if n else None,
        "mean": np.mean(observed) if n else None,
        "sample_sd": np.std(observed, ddof=1) if n > 1 else None,
    }


def check_summary(summary, values, context):
    reference = expected(values)
    if summary.keys() != reference.keys():
        raise ValueError(f"{context}: unexpected fields")
    for key, target in reference.items():
        actual = summary[key]
        if target is None or actual is None:
            matches = target is actual
        else:
            matches = isclose(float(actual), target, abs_tol=1e-11, rel_tol=1e-12)
        if not matches:
            raise ValueError(f"{context} {key}: expected {target}, got {actual}")
    return len(reference)


def main():
    rng = np.random.default_rng(SEED)
    checked = 0
    for index in range(TABLES):
        values = rng.integers(-2000, 2000, size=(index % 55 + 1, 2)) / 10
        values[rng.random(values.shape) < 0.31] = np.nan
        rows = ["id,before,after"]
        for i, row in enumerate(values):
            cells = ["" if np.isnan(n) else str(n) for n in row]
            rows.append(",".join([str(i), *cells]))
        result = beskriv_data.describe(StringIO("\n".join(rows)), ["before", "after"], id_column="id", paired=True)
        before, after = values.T
        checked += check_summary(result["columns"]["before"], before, f"Table {index} before")
        checked += check_summary(result["columns"]["after"], after, f"Table {index} after")
        checked += check_summary(result["pairs"]["after_minus_before"], after - before, f"Table {index} change")
    print(f"Verified {checked} fields across {TABLES} tables with NumPy {np.__version__} (seed {SEED}).")


if __name__ == "__main__":
    main()
