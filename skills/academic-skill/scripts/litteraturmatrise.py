"""Link extraction rows to included studies and reports without pooling outcomes."""

from sjekk_litteraturutvalg import audit
from utvalgstabell import csv_bytes, version

IDENTITY = ("study_id", "report_id", "title", "version")
FIELDS = ("sample", "method", "outcome", "timepoint", "group", "status", "numerator",
          "denominator", "finding", "location", "claim_id", "limitation")
COLUMNS = (*IDENTITY, *FIELDS)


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
