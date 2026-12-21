"""Reconcile the stages of a selection audit before presenting counts."""

STAGES = (
    ("identified", ("unexported",)),
    ("exported", ("duplicates", "pending_screen")),
    ("screened", ("excluded_screen",)),
    ("reports_sought", ("pending_retrieval", "not_retrieved", "pending_full_text")),
    ("reports_assessed", ("excluded_full_text",)),
    ("included_reports", ()),
)
OPEN = ("unexported", "pending_screen", "pending_retrieval", "pending_full_text")


def reconcile(report):
    """Recheck each transition and the reasons and links behind the final counts."""
    counts = dict(report["flow"])
    for stage, outcomes in STAGES:
        for key in (stage, *outcomes, "included_studies"):
            if key == "unexported":
                continue
            if type(counts.get(key)) is not int or counts[key] < 0:
                raise ValueError(f"Missing or invalid count for {key}")
    searches = report["searches"].values()
    gaps = [search["hits"] - search["exported"] for search in searches]
    if any(gap < 0 for gap in gaps) or sum(row["hits"] for row in searches) != counts["identified"]:
        raise ValueError("Search totals disagree with identified records")
    counts["unexported"] = sum(gaps)
    for (stage, outcomes), (next_stage, _) in zip(STAGES[:-1], STAGES[1:], strict=True):
        if counts[stage] != counts[next_stage] + sum(counts[name] for name in outcomes):
            raise ValueError(f"Selection counts do not reconcile at {stage}")
    if sum(report["full_text_reasons"].values()) != counts["excluded_full_text"]:
        raise ValueError("Full-text reasons disagree with the number of exclusions")
    studies = report["reports_by_study"]
    reports = {key for linked in studies.values() for key in linked}
    if len(studies) != counts["included_studies"] or len(reports) != counts["included_reports"]:
        raise ValueError("Study links disagree with the included reports or studies")
    return counts


def is_open(counts):
    return any(counts[key] for key in OPEN)
