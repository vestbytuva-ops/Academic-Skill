"""Verify the published example and every possible completion of small cohorts."""

import json
from pathlib import Path
import subprocess
import sys
import unittest

SKILL = Path(__file__).resolve().parents[1] / "skills/academic-skill"
sys.path.insert(0, str(SKILL / "scripts"))
try:
    from follow_up import compare
finally:
    sys.path.pop(0)


class FollowUp(unittest.TestCase):
    def test_glossary_example(self):
        output = subprocess.check_output([
            sys.executable, "scripts/follow_up.py", "--cohort", "14", "--baseline-yes", "9",
            "--respondents", "8", "--follow-up-yes", "5",
        ], cwd=SKILL)
        result = json.loads(output)
        self.assertEqual(result["follow_up_yes_range"], [5, 11])
        self.assertEqual(result["change_percentage_points"], [-400 / 14, 200 / 14])
        self.assertEqual(result["missing_yes_for_tie"], 4)
        self.assertEqual(result["minimum_missing_yes_for_increase"], 5)

    def test_possible_completions_including_no_responses_and_full_response(self):
        for size in range(1, 7):
            for baseline in range(size + 1):
                for respondents in range(size + 1):
                    for yes in range(respondents + 1):
                        result = compare(size, baseline, respondents, yes)
                        outcomes = range(yes, yes + size - respondents + 1)
                        directions = {"decrease" if n < baseline else "increase" if n > baseline
                                      else "unchanged" for n in outcomes}
                        self.assertEqual(set(result["possible_directions"]), directions)
                        tie = next((n - yes for n in outcomes if n == baseline), None)
                        increase = next((n - yes for n in outcomes if n > baseline), None)
                        self.assertEqual(result["missing_yes_for_tie"], tie)
                        self.assertEqual(result["minimum_missing_yes_for_increase"], increase)

    def test_impossible_counts(self):
        for counts in [(0, 0, 0, 0), (2, 3, 1, 1), (2, 1, 3, 1), (2, 1, 1, 2), (2, 1, 0, -1), (2, 1.5, 1, 0)]:
            with self.subTest(counts=counts), self.assertRaises(ValueError):
                compare(*counts)
