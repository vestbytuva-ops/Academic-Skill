"""Prepare independent worksheets for one stage of a literature review."""

import json
from dataclasses import dataclass
from hashlib import sha256

from forskningsdata import KEY
from sjekk_litteraturutvalg import audit
from utvalgstabell import csv_bytes, plain_cell, read_rows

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


@dataclass(frozen=True)
class Vote:
    decision: str
    reason: str = ""
    location: str = ""
    studies: tuple[str, ...] = ()

    def fields(self):
        return {"decision": self.decision, "reason": self.reason,
                "location": self.location, "study_ids": "|".join(self.studies)}


def parse_vote(row, stage, number):
    decision, reason, location, ids = (row[key].strip() for key in FIELDS)
    context = f"Record {number}"
    if not any((decision, reason, location, ids)):
        return None
    if decision not in ("include", "exclude", "uncertain"):
        raise ValueError(f"{context}: choose include, exclude or uncertain")
    if decision in ("exclude", "uncertain") and not reason:
        raise ValueError(f"{context}: supply a reason")
    if stage == "screen" and location:
        raise ValueError(f"{context}: locations apply to full texts only")
    if stage == "full_text" and decision != "uncertain" and not location:
        raise ValueError(f"{context}: full-text decisions require a location")
    if stage == "full_text" and decision == "include":
        studies = tuple(item.strip() for item in ids.split("|"))
        if any(not KEY.fullmatch(study) for study in studies) or len(set(studies)) != len(studies):
            raise ValueError(f"{context}: expected one or more distinct study IDs separated by |")
    elif ids:
        raise ValueError(f"{context}: only included full texts can have study IDs")
    else:
        studies = ()
    return Vote(decision, reason, location, studies)


def checked_key(row, assigned, seen, number):
    key = row["record_id"]
    if key not in assigned or key in seen:
        raise ValueError(f"Record {number}: unknown, closed or repeated record ID")
    expected = assigned[key].identity()
    if any(row[name].replace("\r\n", "\n") != plain_cell(value) for name, value in expected.items()):
        raise ValueError(f"Record {number}: title, stage or version changed. Check against a fresh template.")
    return key


def read_votes(path, assigned):
    """Entirely absent and blank rows both remain undecided."""
    votes = {}
    for number, row in read_rows(path, COLUMNS):
        key = checked_key(row, assigned, votes, number)
        votes[key] = parse_vote(row, assigned[key].stage, number)
    return votes
