"""Check final decision files against the original independent judgements."""

import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

SKILL = Path(__file__).resolve().parents[1] / "skills/academic-skill"
with patch.object(sys, "path", [str(SKILL / "scripts"), *sys.path]):
    import utvalgsvedtak as decisions
    from utvalgstabell import read_rows
    from vurderingsskjema import FIELDS, Task, Vote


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
