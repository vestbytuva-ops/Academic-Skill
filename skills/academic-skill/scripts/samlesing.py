"""Compare two sets of decisions without changing either reader's record."""

from collections import Counter

from vurderingsskjema import read_votes

STATES = ("agree", "different_decisions", "different_details", "uncertain",
          "missing_first", "missing_second", "missing_both")


def pair_state(first, second):
    if not (first or second):
        return "missing_both", []
    if not first or not second:
        return ("missing_first" if not first else "missing_second"), []
    if "uncertain" in (first.decision, second.decision):
        return "uncertain", []
    if first.decision != second.decision:
        return "different_decisions", []
    differences = []
    if first.reason != second.reason:
        differences.append("reason")
    if first.location != second.location:
        differences.append("location")
    if set(first.studies) != set(second.studies):
        differences.append("study_ids")
    return ("different_details" if differences else "agree"), differences


def agreement(pairs):
    """Unweighted Cohen kappa on original paired binary decisions only."""
    counts = Counter((a.decision, b.decision) for a, b in pairs
                     if a and b and "uncertain" not in (a.decision, b.decision))
    codes = ("include", "exclude")
    table = {a: {b: counts[a, b] for b in codes} for a in codes}
    n = counts.total()
    same = sum(counts[x, x] for x in codes)
    result = {"table": table, "n": n, "same": same, "observed": None, "expected": None, "kappa": None}
    if not n:
        return {**result, "unavailable": "no_paired_binary_decisions"}
    expected_product = sum(sum(counts[x, b] for b in codes) * sum(counts[a, x] for a in codes) for x in codes)
    result.update(observed=same / n, expected=expected_product / n**2)
    if expected_product == n**2:
        return {**result, "unavailable": "no_variation"}
    result["kappa"] = (same * n - expected_product) / (n**2 - expected_product)
    return result


def compare(assigned, first, second):
    """Report categories and local IDs. The original sheets retain the free text."""
    if (first.keys() | second.keys()) - assigned.keys():
        raise ValueError("Decisions supplied for unassigned records")
    counts = Counter()
    review = []
    for key in assigned:
        a, b = first.get(key), second.get(key)
        state, fields = pair_state(a, b)
        counts[state] += 1
        if state != "agree":
            review.append({"id": key, "status": state, "fields": fields,
                           "first": a.decision if a else None, "second": b.decision if b else None})
    metric = agreement((first.get(key), second.get(key)) for key in assigned)
    return {"assigned": len(assigned), "pairs": {state: counts[state] for state in STATES},
            "initial_agreement": metric, "review": review}


def read_pair(assigned, paths):
    first, second = paths
    if first.samefile(second):
        raise ValueError("Provide two separate review files")
    return read_votes(first, assigned), read_votes(second, assigned)
