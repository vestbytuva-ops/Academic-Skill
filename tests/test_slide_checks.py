"""Checks that identify deliberately broken copies as well as intact native slides."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from pptx import Presentation
from pptx.util import Pt

SKILL = Path(__file__).resolve().parents[1] / "skills/academic-skill"
SCRIPTS = SKILL / "scripts"
with patch.object(sys, "path", [str(SCRIPTS), *sys.path]):
    import check_slides as checks
    import lag_fagpresentasjon as slides


def example():
    plan = slides.read_json(SKILL / "assets/research/route-study.json")
    return Presentation(slides.render(slides.validate(plan))[0])


def codes(deck, intent=None):
    return [row["problem"] for row in checks.audit(deck, intent)["issues"]]


class DeckGeometry(unittest.TestCase):
    def setUp(self):
        self.deck = example()
        self.first, self.second = self.deck.slides[0].shapes

    def approval(self):
        return {"overlaps": [{"slide": 1, "shapes": [self.second.shape_id, self.first.shape_id],
                              "reason": "Intentionally placed on the inset."}]}

    def test_nine_page_example_has_clear_margins_and_no_unexplained_collisions(self):
        report = checks.audit(self.deck)
        self.assertEqual(report["issues"], [])
        self.assertEqual(report["slides"], 9)
        self.assertFalse(report["rendered"])
        self.assertEqual(report["shapes"], sum(len(s.shapes) for s in self.deck.slides))

    def test_a_named_overlap_never_excuses_clipping_or_a_different_pair(self):
        intent = self.approval()
        self.assertIn("unused_overlap_reason", codes(self.deck, intent))
        self.second.top = self.first.top
        self.assertIn("overlap", codes(self.deck))
        reviewed = checks.audit(self.deck, intent)
        self.assertEqual(reviewed["issues"], [])
        self.assertEqual(len(reviewed["intentional_overlaps"]), 1)
        self.second.left = Pt(-12)
        self.assertIn("outside_slide", codes(self.deck, intent))
        self.second.left = Pt(6)
        self.assertIn("narrow_margin", codes(self.deck, intent))
        self.deck.slides[1].shapes[1].top = self.deck.slides[1].shapes[0].top
        self.assertIn("overlap", codes(self.deck, intent))

    def test_reasons_cannot_be_blank_duplicated_or_apply_to_whole_slides(self):
        item = self.approval()["overlaps"][0]
        for rows in [[item, item], [{**item, "reason": ""}], [{**item, "slide": True}],
                     [{**item, "shapes": [1]}], [{**item, "shapes": [2, 2]}]]:
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                checks.allowance({"overlaps": rows})

    def test_cli_returns_a_redacted_nonzero_result_for_a_broken_copy(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "private.pptx"
            self.first.top = Pt(-20)
            self.first.text = "Confidential"
            self.deck.save(path)
            run = subprocess.run([sys.executable, "-B", SCRIPTS / "check_slides.py", path],
                                 cwd=tmp, capture_output=True)
            self.assertEqual(run.returncode, 1, run.stderr)
            result = json.loads(run.stdout)
            self.assertEqual(result["issues"][0]["problem"], "outside_slide")
            self.assertNotIn(b"Confidential", run.stdout)
            self.assertNotIn(b"private", run.stdout)
