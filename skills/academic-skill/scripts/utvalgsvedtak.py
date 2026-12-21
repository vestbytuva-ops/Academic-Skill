"""Draft adjudication rows from the originals and bind them to both readers' choices."""

from copy import deepcopy

from samlesing import pair_state
from sjekk_litteraturutvalg import audit
from utvalgstabell import csv_bytes, plain_cell, read_rows
from vurderingsskjema import FIELDS, IDENTITY, checked_key, parse_vote, tasks, version

READERS = ("first", "second")
SOURCE = ("issue", *(f"{reader}_{key}" for reader in READERS for key in FIELDS), "review_version")
COLUMNS = (*IDENTITY, *SOURCE, *FIELDS, "rationale")


def source_fields(task, first, second):
    if not first or not second:
        raise ValueError("Both readers must record a choice for every assigned item first")
    state, _ = pair_state(first, second)
    data = {f"{reader}_{key}": value for reader, vote in zip(READERS, (first, second), strict=True)
            for key, value in vote.fields().items()}
    return {"issue": state, **data, "review_version": version([task.version, data])}


def draft_rows(assigned, first, second):
    """Only identical conclusions and details qualify for prefilled fields."""
    for key, task in assigned.items():
        source = source_fields(task, first.get(key), second.get(key))
        proposed = first[key].fields() if source["issue"] == "agree" else dict.fromkeys(FIELDS, "")
        yield {**task.identity(), **source, **proposed, "rationale": ""}


def draft(assigned, first, second, delimiter="semicolon"):
    return csv_bytes(COLUMNS, draft_rows(assigned, first, second), delimiter)


def read_decisions(path, assigned, first, second):
    """Never reuse an adjudication against changed, missing or edited source columns."""
    decided = {}
    for number, row in read_rows(path, COLUMNS):
        key = checked_key(row, assigned, decided, number)
        task = assigned[key]
        source = source_fields(task, first.get(key), second.get(key))
        if any(row[name].replace("\r\n", "\n") != plain_cell(value) for name, value in source.items()):
            raise ValueError(f"Record {number}: original reviews changed. Generate a new decision sheet.")
        # Preserve original text when the CSV writer had to quote a formula-like prefix.
        for name, value in first[key].fields().items():
            if row[name] == plain_cell(value):
                row[name] = value
        vote = parse_vote(row, task.stage, number)
        if not vote or vote.decision == "uncertain":
            raise ValueError(f"Record {number}: supply a final include or exclude decision")
        rationale = row["rationale"].strip()
        if (source["issue"] != "agree" or pair_state(first[key], vote)[0] != "agree") and not rationale:
            raise ValueError(f"Record {number}: explain the resolution or override in rationale")
        event = {"stage": task.stage, "review_version": source["review_version"],
                 "first": first[key].decision, "second": second[key].decision,
                 "issue": source["issue"], "decision": vote.decision}
        if rationale:
            event["rationale"] = rationale
        decided[key] = vote, event
    if decided.keys() != assigned.keys():
        raise ValueError("Missing final decisions. Preserve one row for every assigned record.")
    return decided


def apply_decisions(log, stage, first, second, path):
    """Apply explicit final decisions to a new log and validate the new counts."""
    assigned = tasks(log, stage)
    decided = read_decisions(path, assigned, first, second)
    updated = deepcopy(log)
    for row in updated["records"]:
        key = row["id"].strip()
        if key not in decided:
            continue
        vote, event = decided[key]
        history = row.setdefault("review_rounds", [])
        if not isinstance(history, list):
            raise ValueError("Expected review_rounds to be a list")
        history.append(event)
        if vote.decision == "exclude":
            row["status"] = "excluded_" + stage
        elif stage == "screen":
            row["status"] = "pending_retrieval"
        else:
            row["status"] = "included"
            row["study_ids"] = list(vote.studies)
        for field in ("location", "reason"):
            value = getattr(vote, field)
            if value:
                row[field] = value
            else:
                row.pop(field, None)
    audit(updated)
    return updated
