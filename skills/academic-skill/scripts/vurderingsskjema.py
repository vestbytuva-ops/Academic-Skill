"""Prepare independent worksheets for one stage of a literature review."""

import json
from dataclasses import dataclass
from hashlib import sha256

from sjekk_litteraturutvalg import audit
from utvalgstabell import csv_bytes

PENDING = {"screen": "pending_screen", "full_text": "pending_full_text"}
IDENTITY = ("record_id", "title", "stage", "version")
FIELDS = ("decision", "reason", "location", "study_ids")
COLUMNS = (*IDENTITY, *FIELDS)


def version(data):
    """Bind a row to the review context for change detection, not authentication."""
    canonical = json.dumps(data, sort_keys=True, ensure_ascii=True, allow_nan=False, separators=(",", ":"))
    return "v1-" + sha256(canonical.encode("utf-8")).hexdigest()[:24]


@dataclass(frozen=True)
class Task:
    key: str
    title: str
    stage: str
    version: str

    def identity(self):
        return dict(zip(IDENTITY, (self.key, self.title, self.stage, self.version), strict=True))


def tasks(log, stage):
    """Keep pending records in log order. Changes in other rows do not invalidate a vote."""
    audit(log)
    if stage not in PENDING:
        raise ValueError("Expected screen or full_text")
    result = {}
    context = [log["question"], log["criteria"], stage]
    for row in log["records"]:
        if row["status"].strip() == PENDING[stage]:
            key = row["id"].strip()
            identity = [row.get(field) for field in ("search", "original_id", "title", "DOI")]
            result[key] = Task(key, row["title"], stage, version([context, key, identity]))
    if not result:
        raise ValueError(f"No records awaiting {stage}")
    return result


def template(assigned, delimiter="semicolon"):
    return csv_bytes(COLUMNS, ({**task.identity(), **dict.fromkeys(FIELDS, "")}
                               for task in assigned.values()), delimiter)
