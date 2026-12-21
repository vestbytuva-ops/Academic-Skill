"""Check final decision files against the original independent judgements."""

import sys
import unittest
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

SKILL = Path(__file__).resolve().parents[1] / "skills/academic-skill"
with patch.object(sys, "path", [str(SKILL / "scripts"), *sys.path]):
    import utvalgsvedtak as decisions
    from forskningsdata import read_json
    from utvalgstabell import csv_bytes, read_rows
    from vurderingsskjema import FIELDS, Task, Vote, tasks


class Draft(unittest.TestCase):
    def setUp(self):
        self.assigned = {k: Task(k, "Work", "screen", "v1") for k in "ABCD"}
        yes, no = Vote("include"), Vote("exclude", "=private")
        self.first = dict.fromkeys(self.assigned, no)
        self.second = {"A": no, "B": yes, "C": Vote("exclude", "Other"), "D": Vote("uncertain", "Abstract")}

    def test_prefill_only_agreements_and_preserve_both_readers_details(self):
        with TemporaryDirectory() as root:
            path = Path(root) / "decisions.csv"
            path.write_bytes(decisions.draft(self.assigned, self.first, self.second))
            rows = [r for _, r in read_rows(path, decisions.COLUMNS)]
            self.assertEqual([r["issue"] for r in rows], ["agree", "different_decisions", "different_details", "uncertain"])
            self.assertEqual(rows[0]["decision"], "exclude")
            self.assertEqual(rows[0]["reason"], "'=private")
            self.assertTrue(all(r[key] == "" for r in rows[1:] for key in FIELDS))
            self.assertEqual(rows[1]["first_decision"], "exclude")
            self.assertEqual(rows[1]["second_decision"], "include")
            self.assertEqual(rows[2]["second_reason"], "Other")
            self.assertEqual(rows[3]["second_reason"], "Abstract")

    def test_changed_or_missing_reviews_cannot_reuse_the_same_proposal(self):
        def source():
            return decisions.source_fields(self.assigned["A"], self.first["A"], self.second["A"])
        original = source()
        self.first["A"] = Vote("exclude", "New reason")
        self.assertNotEqual(source()["review_version"], original["review_version"])
        self.first.pop("C")
        with self.assertRaisesRegex(ValueError, "Both readers"):
            decisions.draft(self.assigned, self.first, self.second)

class Adjudication(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "final.csv"
        self.log = read_json(SKILL / "assets/litteraturutvalg.json")
        for i in (1, 2):
            self.log["records"][i].update(status="pending_screen")
        self.assigned = tasks(self.log, "screen")
        self.first = {"A2": Vote("include"), "A3": Vote("exclude", "=private")}
        self.second = dict(self.first, A2=Vote("exclude", "Age"))
        self.rows = list(decisions.draft_rows(self.assigned, self.first, self.second))
        self.rows[0].update(decision="include", rationale="Read methods first")

    def apply(self):
        self.path.write_bytes(csv_bytes(decisions.COLUMNS, self.rows))
        return decisions.apply_decisions(self.log, "screen", self.first, self.second, self.path)

    def test_a_first_pass_inclusion_only_advances_to_retrieval(self):
        before = deepcopy(self.log)
        self.rows.reverse()
        updated = self.apply()
        self.assertEqual(before, self.log)
        records = updated["records"]
        self.assertEqual(records[0], before["records"][0])
        self.assertEqual(records[1]["status"], "pending_retrieval")
        self.assertNotIn("study_ids", records[1])
        self.assertNotIn("reason", records[1])
        self.assertEqual(records[1]["review_rounds"][0]["rationale"], "Read methods first")
        self.assertEqual(records[2]["status"], "excluded_screen")
        self.assertEqual(records[2]["reason"], "=private")

    def test_unexplained_overrides_missing_decisions_and_stale_rounds_fail(self):
        original = deepcopy(self.rows)
        for index, change in ((0, {"rationale": ""}), (1, {"decision": "include"}),
                              (0, {"decision": "uncertain", "reason": "Not decided"}),
                              (0, {"first_decision": "exclude"}), (0, {"review_version": "old"})):
            self.rows = deepcopy(original)
            self.rows[index].update(change)
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.apply()
        self.rows = original[1:]
        with self.assertRaisesRegex(ValueError, "Missing final"):
            self.apply()
        self.rows = original
        self.first["A2"] = Vote("exclude", "Age")
        with self.assertRaisesRegex(ValueError, "original reviews changed"):
            self.apply()

    def test_full_text_inclusion_records_location_and_multiple_studies_with_history(self):
        row = self.log["records"][5]
        row.update(status="pending_full_text", review_rounds=[{"stage": "screen"}])
        assigned = tasks(self.log, "full_text")
        votes = {"B2": Vote("include", location="Table 2", studies=("S1", "S2"))}
        self.path.write_bytes(decisions.draft(assigned, votes, votes))
        updated = decisions.apply_decisions(self.log, "full_text", votes, votes, self.path)
        final = updated["records"][5]
        self.assertEqual((final["status"], final["location"], final["study_ids"]), ("included", "Table 2", ["S1", "S2"]))
        self.assertEqual([e["stage"] for e in final["review_rounds"]], ["screen", "full_text"])
        self.assertEqual(row["review_rounds"], [{"stage": "screen"}])
