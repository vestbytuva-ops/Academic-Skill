"""Guard against accidental changes to the numerical evidence in a statement."""

import sys
import unittest
from pathlib import Path
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/academic-skill/scripts"
with patch.object(sys, "path", [str(SCRIPTS), *sys.path]):
    from tallbelegg import compare


class NumericalEvidence(unittest.TestCase):
    def test_claim_cannot_promote_nine_of_fourteen_to_everyone(self):
        excerpt = ["9 av 14 studenter brukte ordlisten."]
        for claim in ["9 av 14", "9 of 14.", "9 out of 14", "9/14"]:
            with self.subTest(claim=claim):
                self.assertEqual(compare(claim, excerpt), {"checked": 1, "unmatched": []})
        for claim in ["14 av 14", "9 av 15", "14/9", "18 av 28"]:
            with self.subTest(claim=claim):
                self.assertEqual(compare(claim, excerpt)["unmatched"], [1])

    def test_no_recombination_of_counts_from_unrelated_quotes(self):
        self.assertEqual(compare("9 av 14", ["9 av 10", "2 av 14"])["unmatched"], [1])
        self.assertEqual(compare("9 av 14", ["9", "14"])["unmatched"], [1])
        self.assertEqual(compare("9 av 14 og 5 av 8", ["9 av 14.", "5/8."])["unmatched"], [])

    def test_reuse_and_omission_are_distinct(self):
        self.assertEqual(compare("12, 6, 12.", ["12, 6, 7."])["unmatched"], [3])
        self.assertEqual(compare("Just 6", ["12, 6, 7."])["unmatched"], [])
        self.assertEqual(compare("None", ["All 12"])["checked"], 0)

    def test_no_binary_float_rounding_or_lost_sign(self):
        self.assertEqual(compare("−0,35", ["-0.350"])["unmatched"], [])
        self.assertEqual(compare("0.35", ["−0,35"])["unmatched"], [1])
        self.assertEqual(compare("9007199254740993", ["9007199254740992"])["unmatched"], [1])
