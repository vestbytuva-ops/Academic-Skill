"""Link extraction rows to included studies and reports without pooling outcomes."""

import re
from collections import Counter, defaultdict
from dataclasses import dataclass

from forskningsdata import KEY
from matrisebelegg import check, label
from sjekk_litteraturutvalg import audit
from utvalgstabell import csv_bytes, plain_cell, read_rows, version

IDENTITY = ("study_id", "report_id", "title", "version")
FIELDS = ("sample", "method", "outcome", "timepoint", "group", "status", "numerator",
          "denominator", "finding", "location", "claim_id", "limitation")
COLUMNS = (*IDENTITY, *FIELDS)
STATUSES = ("count", "text", "not_reported", "not_measured", "unclear")
CONTEXT = ("sample", "method", "outcome", "timepoint", "group", "status", "location", "limitation")


def index(log):
    """Every included study–report association is a distinct starting point."""
    report = audit(log)
    records = {r["id"].strip(): r for r in log["records"]}
    links = {}
    for study, reports in report["reports_by_study"].items():
        for key in reports:
            row = records[key]
            stamp = version([log["question"], log["criteria"], study, key,
                             row["title"], row.get("DOI"), row.get("original_id"), row["search"]])
            links[study, key] = dict(study_id=study, report_id=key, title=row["title"], version=stamp)
    return report, links


def template(log, delimiter="semicolon"):
    report, links = index(log)
    if not links:
        raise ValueError("No included reports with study IDs to extract")
    content = csv_bytes(COLUMNS, ({**identity, **dict.fromkeys(FIELDS, "")}
                                  for identity in links.values()), delimiter)
    return content, {"rows": len(links), "studies": report["flow"]["included_studies"],
                     "reports": report["flow"]["included_reports"], "selection_checks": len(report["review"])}


@dataclass(frozen=True)
class Observation:
    number: int
    link: tuple[str, str]
    fields: dict[str, str]
    count: tuple[int, int] | None


def parse_observation(number, row, links):
    link = row["study_id"], row["report_id"]
    context = f"Row {number}"
    if link not in links:
        raise ValueError(f"{context}: unknown or excluded study–report link")
    for name in ("title", "version"):
        if row[name].replace("\r\n", "\n") != plain_cell(links[link][name]):
            raise ValueError(f"{context}: source changed. Check against a new matrix template.")
    data = {key: row[key].strip() for key in FIELDS}
    status = data["status"]
    if status and status not in STATUSES:
        raise ValueError(f"{context}: expected one of {', '.join(STATUSES)}")
    if data["claim_id"] and not KEY.fullmatch(data["claim_id"]):
        raise ValueError(f"{context}: invalid claim ID")
    values = data["numerator"], data["denominator"]
    count = None
    if status == "count":
        if not all(re.fullmatch("[0-9]+", value) for value in values):
            raise ValueError(f"{context}: count needs an integer numerator and denominator")
        n, total = map(int, values)
        if not 0 <= n <= total or total == 0:
            raise ValueError(f"{context}: expected 0 <= numerator <= denominator and positive denominator")
        count = n, total
    elif any(values):
        raise ValueError(f"{context}: only count rows can contain a numerator or denominator")
    if status == "text" and not data["finding"]:
        raise ValueError(f"{context}: supply the text finding")
    if status not in ("count", "text") and data["finding"]:
        raise ValueError(f"{context}: use the limitation field to explain unavailable evidence")
    return Observation(number, link, data, count)


def observations(path, links):
    return [parse_observation(number, row, links) for number, row in read_rows(path, COLUMNS)]


def repeated_measures(rows, review):
    """Identify possible overlap. Never infer paired observations or pool counts."""
    measurements = defaultdict(list)
    series = defaultdict(list)
    for row in rows:
        outcome, group, when = (label(row.fields[key]) for key in ("outcome", "group", "timepoint"))
        if not (outcome and group and when):
            continue
        key = row.link[0], outcome, group
        measurements[key, when].append(row)
        if row.count is not None:
            series[key].append((when, row.number, row.count[1]))
    for group in measurements.values():
        if len(group) == 1:
            continue
        numbers = [row.number for row in group]
        code = "possible_overlap" if len({row.link for row in group}) > 1 else "repeated_measure"
        review.append({"code": code, "rows": numbers})
        if len({row.count for row in group if row.count is not None}) > 1:
            review.append({"code": "conflicting_counts", "rows": numbers})
    return [[number for _, number, _ in points] for points in series.values()
            if len({t for t, _, _ in points}) > 1 and len({d for _, _, d in points}) > 1]


def analyze(log, path, *, ledger=None, bindings=()):
    """Return private observations separately from a report limited to IDs, counts and checks."""
    selection, links = index(log)
    if not links:
        raise ValueError("No included reports with study IDs to extract")
    rows = observations(path, links)
    seen = {row.link for row in rows}
    statuses = Counter(row.fields["status"] for row in rows)
    review = []
    if selection["review"]:
        review.append({"code": "selection_pending", "checks": len(selection["review"])})
    for study, report in links:
        if (study, report) not in seen:
            review.append({"code": "missing_link", "study_id": study, "report_id": report})
    for row in rows:
        missing = [key for key in CONTEXT if not row.fields[key]]
        if missing:
            review.append({"code": "missing_context", "row": row.number, "fields": missing})
        if row.fields["status"] == "unclear":
            review.append({"code": "unclear_result", "row": row.number})
    changes = repeated_measures(rows, review)
    summary = {
        "scope": "matrix", "rows": len(rows), "studies": selection["flow"]["included_studies"],
        "reports": selection["flow"]["included_reports"], "expected_links": len(links),
        "represented_links": len(seen), "statuses": {key: statuses[key] for key in STATUSES},
        "unclassified": statuses[""], "different_denominators": changes, "review": review,
    }
    if ledger is not None:
        check(rows, log, ledger, summary, bindings)
    elif bindings:
        raise ValueError("Source files require a research ledger")
    return rows, summary
