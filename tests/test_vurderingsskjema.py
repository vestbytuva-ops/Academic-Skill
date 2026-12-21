"""Exercise the assignment and import boundaries with fictional selection rows."""

import sys
import unittest
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

SKILL = Path(__file__).resolve().parents[1] / "skills/academic-skill"
with patch.object(sys, "path", [str(SKILL / "scripts"), *sys.path]):
    import vurderingsskjema as sheets
    from forskningsdata import read_json
    from utvalgstabell import csv_bytes, read_rows


def example():
    log = read_json(SKILL / "assets/litteraturutvalg.json")
    for i, stage in ((1, "screen"), (2, "screen"), (5, "full_text")):
        row = log["records"][i]
        row["status"] = "pending_" + stage
        row.pop("reason")
        row.pop("location", None)
    return log


class Assignments(unittest.TestCase):
    def test_assign_only_pending_rows_and_never_disclose_previous_notes(self):
        log = example()
        log["records"][1].update(note="Private", title="=2+2")
        before = deepcopy(log)
        self.assertEqual(list(sheets.tasks(log, "full_text")), ["B2"])
        screen = sheets.tasks(log, "screen")
        self.assertEqual(list(screen), ["A2", "A3"])
        with TemporaryDirectory() as d:
            path = Path(d) / "reader.csv"
            for delimiter in ("semicolon", "comma"):
                path.write_bytes(sheets.template(screen, delimiter))
                self.assertNotIn(b"Private", path.read_bytes())
                rows = list(read_rows(path, sheets.COLUMNS))
                self.assertEqual(rows[0][1]["title"], "'=2+2")
                self.assertTrue(all(row[key] == "" for _, row in rows for key in sheets.FIELDS))
        self.assertEqual(log, before)

    def test_context_follows_identifiers_across_sorting_and_changes_with_criteria_or_record(self):
        log = example()
        initial = sheets.tasks(log, "screen")
        log["records"].reverse()
        self.assertEqual(sheets.tasks(log, "screen"), initial)
        log["records"][-2]["DOI"] = "10.0000/revised"
        changed = sheets.tasks(log, "screen")
        self.assertNotEqual(changed["A2"].version, initial["A2"].version)
        self.assertEqual(changed["A3"], initial["A3"])
        log["criteria"] += " Revised scope."
        self.assertNotEqual(sheets.tasks(log, "screen")["A3"].version, initial["A3"].version)

    def test_no_invented_work_when_a_stage_is_done(self):
        for stage in ("screen", "full_text", "other"):
            with self.assertRaises(ValueError):
                sheets.tasks(read_json(SKILL / "assets/litteraturutvalg.json"), stage)

class ReaderInput(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "reader.csv"
        self.assigned = sheets.tasks(example(), "screen")
        self.blank = dict.fromkeys(sheets.FIELDS, "")

    def test_blank_rows_and_missing_records_remain_open_across_sort_orders(self):
        a, b = self.assigned.values()
        first = {**a.identity(), **self.blank}
        second = {**b.identity(), **self.blank, "decision": "uncertain", "reason": "Missing abstract"}
        self.path.write_bytes(csv_bytes(sheets.COLUMNS, [second, first]))
        votes = sheets.read_votes(self.path, self.assigned)
        self.assertIsNone(votes["A2"])
        self.assertEqual(votes["A3"], sheets.Vote("uncertain", "Missing abstract"))
        self.path.write_bytes(csv_bytes(sheets.COLUMNS, [first]))
        self.assertNotIn("A3", sheets.read_votes(self.path, self.assigned))

    def test_stale_or_duplicate_entries_fail_without_echoing_cell_data(self):
        task = self.assigned["A2"]
        row = {**task.identity(), **self.blank, "decision": "include"}
        for data in [[row, row], *[[dict(row, **{key: "Private"})] for key in sheets.IDENTITY]]:
            self.path.write_bytes(csv_bytes(sheets.COLUMNS, data))
            with self.assertRaises(ValueError) as error:
                sheets.read_votes(self.path, self.assigned)
            self.assertNotIn("Private", str(error.exception))

    def test_full_text_needs_a_location_and_identifies_studies_only_on_inclusion(self):
        good = dict(self.blank, decision="include", location="Table 1", study_ids="Trial1 | Trial2")
        vote = sheets.parse_vote(good, "full_text", 2)
        self.assertEqual(vote.studies, ("Trial1", "Trial2"))
        self.assertEqual(sheets.parse_vote(vote.fields(), "full_text", 2), vote)
        for edits in (dict(location=""), dict(study_ids=""), dict(study_ids="A|A"),
                      dict(study_ids="A|"), dict(study_ids="A B"), dict(decision="exclude", reason="Other")):
            with self.subTest(edits=edits), self.assertRaises(ValueError):
                sheets.parse_vote({**good, **edits}, "full_text", 2)
        for edits in (dict(reason="Orphan"), dict(decision="uncertain"), dict(decision="exclude"),
                      dict(decision="include", location="Table 1"), dict(decision="yes")):
            with self.assertRaises(ValueError):
                sheets.parse_vote({**self.blank, **edits}, "screen", 2)
