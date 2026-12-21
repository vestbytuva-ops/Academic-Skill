"""Verify the flow independently of the format used to present it."""

import sys
import unittest
from copy import deepcopy
from itertools import product
from pathlib import Path
from unittest.mock import patch

SKILL = Path(__file__).resolve().parents[1] / "skills/academic-skill"
with patch.object(sys, "path", [str(SKILL / "scripts"), *sys.path]):
    import sjekk_litteraturutvalg as selection
    import utvalgsflyt as flow


class Transitions(unittest.TestCase):
    def setUp(self):
        self.log = selection.read_json(SKILL / "assets/litteraturutvalg.json")

    def test_each_count_is_required_and_an_inconsistent_transition_stops_output(self):
        report = selection.audit(self.log)
        before = deepcopy(report)
        self.assertFalse(flow.is_open(flow.reconcile(report)))
        self.assertEqual(report, before)
        for name in report["flow"]:
            for bad in (True, -1, None, report["flow"][name] + 1):
                changed = deepcopy(report)
                changed["flow"][name] = bad
                with self.subTest(name=name, value=bad), self.assertRaises(ValueError):
                    flow.reconcile(changed)
        report["full_text_reasons"].clear()
        with self.assertRaisesRegex(ValueError, "reasons"):
            flow.reconcile(report)

    def test_all_status_pairs_with_complete_and_incomplete_exports(self):
        base = self.log["records"][0]
        self.log["searches"] = self.log["searches"][:1]
        for first, second, gap in product(selection.STATUSES, selection.STATUSES, (0, 1)):
            self.log["searches"][0]["hits"] = 3 + gap
            self.log["records"] = [base]
            for key, status in (("X", first), ("Y", second)):
                item = dict(id=key, status=status, search="A", reason="Reason", title="Work", location="Page")
                if status == "included":
                    item["study_ids"] = ["kurs1", "kurs2"]
                if status == "duplicate":
                    item["duplicate_of"] = "A1"
                self.log["records"].append(item)
            result = flow.reconcile(selection.audit(self.log))
            expected = gap or first.startswith("pending_") or second.startswith("pending_")
            self.assertEqual(flow.is_open(result), bool(expected))
            self.assertEqual(result["unexported"], gap)
            self.assertEqual(result["included_reports"], 1 + (first, second).count("included"))
            self.assertEqual(result["included_studies"], 1 + int("included" in (first, second)))
