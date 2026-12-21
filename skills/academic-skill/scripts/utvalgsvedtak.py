"""Draft adjudication rows from the originals and bind them to both readers' choices."""

from samlesing import pair_state
from utvalgstabell import csv_bytes
from vurderingsskjema import FIELDS, IDENTITY, version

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
