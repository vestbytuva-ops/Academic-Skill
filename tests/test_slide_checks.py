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

class DeclaredContrast(unittest.TestCase):
    def test_srgb_uses_the_unrounded_ratio(self):
        self.assertEqual(checks.ratio("000000", "FFFFFF"), 21.0)
        self.assertLess(checks.ratio("777777", "FFFFFF"), 4.5)
        self.assertGreater(checks.ratio("767676", "FFFFFF"), 4.5)

    def test_small_text_and_large_bold_text_use_different_thresholds(self):
        from pptx.dml.color import RGBColor
        deck = example()
        page = deck.slides[1]
        page.background.fill.fore_color.rgb = RGBColor.from_string("FFFFFF")
        paragraph = page.shapes[-1].text_frame.paragraphs[0]
        paragraph.font.color.rgb = RGBColor.from_string("777777")
        self.assertIn("low_text_contrast", codes(deck))
        paragraph.font.size = Pt(14)
        paragraph.font.bold = True
        self.assertEqual(codes(deck), [])
        paragraph.runs[0].font.color.rgb = RGBColor.from_string("EEEEEE")
        self.assertIn("low_text_contrast", codes(deck))

    def test_native_table_colors_and_unresolved_fills_are_not_skipped(self):
        from pptx.dml.color import RGBColor
        deck = example()
        table = deck.slides[5].shapes[1].table
        table.cell(0, 1).fill.fore_color.rgb = RGBColor.from_string("FFFFFF")
        table.cell(1, 1).fill.background()
        result = checks.audit(deck)
        self.assertEqual(result["contrast"]["unresolved_runs"], 1)
        self.assertGreater(result["contrast"]["tested_runs"], 30)
        self.assertCountEqual([row["problem"] for row in result["issues"]],
                              ["inspect_contrast", "low_text_contrast"])

    def test_theme_links_are_counted_separately_from_direct_text(self):
        deck = example()
        run = deck.slides[-1].shapes[-1].text_frame.paragraphs[0].runs[0]
        run.hyperlink.address = "https://example.org"
        self.assertEqual(checks.audit(deck)["contrast"]["linked_runs"], 1)

class NativeBounds(unittest.TestCase):
    def setUp(self):
        self.deck = example()
        self.rows = [{"page": page, "shape": key, "row": r, "column": c, "ink": list(box)}
                     for (page, key, r, c), box in checks.text_boxes(self.deck)]
        self.receipt = {"format": "academic-powerpoint-bounds/1", "sha256": "a" * 64,
                        "version": "16.0", "build": "test", "slides": 9, "readings": self.rows}

    def measure(self, **changes):
        result = checks.audit(self.deck)
        checks.include_measurements(result, self.deck, {**self.receipt, **changes}, "a" * 64)
        return result

    def test_clipping_a_cell_and_an_ordinary_text_box_keeps_both_locations(self):
        result = self.measure()
        self.assertTrue(result["rendered"])
        self.assertFalse(result["issues"])
        self.rows[0]["ink"][0] -= 7
        cell = next(row for row in self.rows if row["row"] == 4 and row["column"] == 3)
        cell["ink"][3] += 12
        issues = self.measure()["issues"]
        self.assertEqual([row["points"] for row in issues], [7.0, 12.0])
        self.assertEqual(issues[1]["cell"], [4, 3])

    def test_native_table_text_is_measured_from_its_own_anchor(self):
        for row in self.rows:
            if row["row"]:
                row["ink"] = [7.2, -10.2, 90.0, 20.4]
        report = self.measure()
        self.assertEqual(report["powerpoint"]["cell_dimensions_only"], 12)
        self.assertFalse(report["issues"])

    def test_stale_partial_empty_or_invalid_readings_cannot_claim_rendered_coverage(self):
        for edit in [{"sha256": "b" * 64}, {"slides": 8}, {"readings": self.rows[1:]},
                     {"readings": self.rows + self.rows}, {"readings": []},
                     {"readings": [{**self.rows[0], "ink": [1, 2, 3, float("inf")]}]}]:
            with self.assertRaises(ValueError):
                self.measure(**edit)
