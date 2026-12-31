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

class ReadingOrder(unittest.TestCase):
    def test_alt_text_table_heading_and_source_are_checked_independently(self):
        deck = example()
        table = deck.slides[5].shapes[1]
        table._element.nvGraphicFramePr.cNvPr.set("descr", "")
        table.table.first_row = False
        deck.slides[5].shapes[2].text = " "
        chart = deck.slides[4].shapes[1]
        chart._element.nvGraphicFramePr.cNvPr.attrib.pop("descr")
        arrow = deck.slides[3].shapes[3]
        arrow._element.nvSpPr.cNvPr.attrib.pop("descr")
        issues = codes(deck)
        self.assertEqual(issues.count("missing_alt"), 3)
        self.assertIn("missing_header_row", issues)
        self.assertIn("empty_source", issues)

    def test_xml_order_changes_are_detected_even_when_objects_have_not_moved(self):
        deck = example()
        page = deck.slides[3]
        first, second = page.shapes[1], page.shapes[2]
        first._element.addprevious(second._element)
        issues = codes(deck)
        self.assertEqual(issues, ["reading_order"])
        page.shapes[-1]._element.addnext(page.shapes[0]._element)
        self.assertIn("title_not_first", codes(deck))
        self.assertIn("content_after_source", codes(deck))

    def test_missing_source_and_empty_title_do_not_pass_an_otherwise_valid_copy(self):
        deck = example()
        page = deck.slides[6]
        last = page.shapes[-1]._element
        last.getparent().remove(last)
        page.shapes.title.text = ""
        self.assertCountEqual(codes(deck), ["missing_navigation_title", "missing_source"])
