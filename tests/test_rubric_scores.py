"""Check weighted arithmetic and refusal to misrepresent incomplete assessments."""

from decimal import Decimal
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

SKILL = Path(__file__).resolve().parents[1] / "skills/academic-skill"
with patch.object(sys, "path", [str(SKILL / "scripts"), *sys.path]):
    from rubric_scores import summarize


class RubricScores(unittest.TestCase):
    def test_worked_example_from_cli(self):
        result = json.loads(subprocess.check_output(
            [sys.executable, "scripts/rubric_scores.py", "assets/rubric-example.json"], cwd=SKILL))
        self.assertEqual(result["reviewed_weight"], 75)
        self.assertEqual(result["reviewed_points"], 53)
        self.assertEqual(result["possible_total"], [53, 78])
        self.assertIsNone(result["weighted_score"])
        self.assertEqual([row["id"] for row in result["unresolved"]], ["reflection"])

    def test_complete_and_unreviewed_weights_include_boundary_scores(self):
        a = {"id": "a", "weight": Decimal("33.3"), "score": 0, "basis": "Reviewed"}
        b = {"id": "b", "weight": Decimal("66.7"), "score": 100, "basis": "Reviewed"}
        result = summarize({"criteria": [a, b]})
        self.assertEqual(result["weighted_score"], 66.7)
        self.assertEqual(result["possible_total"], [66.7, 66.7])
        result = summarize({"criteria": [dict(a, score=None), dict(b, score=None)]})
        self.assertEqual(result["reviewed_weight"], 0)
        self.assertEqual(result["possible_total"], [0, 100])
        self.assertIsNone(result["weighted_score"])

    def test_rejects_invalid_weights_scores_and_ids(self):
        row = {"id": "analysis", "weight": 100, "score": 50, "basis": "Reviewed"}
        for criteria in ([dict(row, weight=99)], [dict(row, weight=True)], [dict(row, score=101)],
                         [dict(row, score=False)], [dict(row, basis="")], [row, row], []):
            with self.subTest(criteria=criteria), self.assertRaises(ValueError):
                summarize({"criteria": criteria})
