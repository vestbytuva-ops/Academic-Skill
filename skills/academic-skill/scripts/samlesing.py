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
    return {"assigned": len(assigned), "pairs": {state: counts[state] for state in STATES}, "review": review}


def read_pair(assigned, paths):
    first, second = paths
    if first.samefile(second):
        raise ValueError("Provide two separate review files")
    return read_votes(first, assigned), read_votes(second, assigned)
