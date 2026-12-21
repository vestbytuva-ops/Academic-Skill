"""Link extraction rows to included studies and reports without pooling outcomes."""

import re
from dataclasses import dataclass

from forskningsdata import KEY
from sjekk_litteraturutvalg import audit
from utvalgstabell import csv_bytes, plain_cell, read_rows, version

IDENTITY = ("study_id", "report_id", "title", "version")
FIELDS = ("sample", "method", "outcome", "timepoint", "group", "status", "numerator",
          "denominator", "finding", "location", "claim_id", "limitation")
COLUMNS = (*IDENTITY, *FIELDS)
STATUSES = ("count", "text", "not_reported", "not_measured", "unclear")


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
