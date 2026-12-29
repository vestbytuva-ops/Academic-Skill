"""Verify that source-led layouts survive a round-trip through python-pptx."""

from copy import deepcopy
from datetime import datetime, timezone
from importlib import util
from io import BytesIO
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET
from zipfile import ZipFile


SKILL = Path(__file__).resolve().parents[1] / "skills/academic-skill"
with patch.object(sys, "path", [str(SKILL / "scripts"), *sys.path]):
    import lag_fagpresentasjon as slides
    from animate_powerpoint import inspect_file


def shapes(slide):
    return {shape.name: shape for shape in slide.shapes}


@unittest.skipUnless(util.find_spec("pptx"), "requires optional python-pptx")
class EvidenceTalk(unittest.TestCase):
    def setUp(self):
        self.plan = json.loads((SKILL / "assets/research/evidence-talk.json").read_text(encoding="utf-8"))

    def reopen(self):
        from pptx import Presentation

        buffer = BytesIO()
        slides.build(slides.validate(self.plan)).save(buffer)
        return Presentation(buffer)

    def test_question_reveal_and_excerpt_keep_separate_editable_text_and_sources(self):
        deck = self.reopen()
        self.assertEqual(len(deck.slides), 6)
        first, second, excerpt = (shapes(deck.slides[i]) for i in (1, 2, 4))
        self.assertEqual(first["!!Delayed"].text, second["!!Delayed"].text)
        self.assertEqual(second["!!Delayed"].text, "53%")
        self.assertGreater(first["!!Delayed"].width, second["!!Delayed"].width)
        self.assertIn("59%", second["Title"].text)
        self.assertIn("equivalent", second["Main points"].text)
        self.assertIn("Table 2", second["Exhibit source"].text)
        self.assertIn("3.1.3", excerpt["Exhibit source"].text)
        self.assertEqual(excerpt["Excerpt"].text, self.plan["slides"][3]["quote"]["text"])
        self.assertIn("notes", excerpt["Prompt"].text)
        self.assertIn("Time 24 s", deck.slides[4].notes_slide.notes_text_frame.text)

    def test_native_chart_scale_alt_and_emphasis_do_not_alter_data(self):
        exhibit = shapes(self.reopen().slides[3])["Exhibit"]
        chart = exhibit.chart
        self.assertEqual(chart.series[0].values, (59, 54, 53, 50))
        self.assertEqual((chart.value_axis.minimum_scale, chart.value_axis.maximum_scale), (0, 100))
        self.assertFalse(chart.value_axis.has_major_gridlines)
        self.assertGreater(chart.series[0].points[2].format.line.width, 0)
        self.assertIn("2×, 53%", exhibit._element.nvGraphicFramePr.cNvPr.get("descr"))

    def test_reference_and_notes_keep_the_clean_clickable_destination(self):
        expected = "https://example.org/paper?a=7%2F2#page=4"
        self.plan["sources"]["M"]["url"] = "https://example.org/paper?a=7%2F2&utm_source=chatgpt.com#page=4"
        deck = self.reopen()
        self.assertTrue(deck.slides[1].notes_slide.notes_text_frame.text.endswith(expected))
        paragraph = shapes(deck.slides[-1])["Bibliography"].text_frame.paragraphs[0]
        self.assertEqual(paragraph.runs[-1].text, expected)
        self.assertEqual(paragraph.runs[-1].hyperlink.address, expected)
        self.assertIsNone(paragraph.runs[0].hyperlink.address)

    def test_invalid_urls_do_not_become_live_links(self):
        for address in ["file:///C:/private", "https://user:password@example.com", "bad", "https://x.org/a\nb",
                        "https://x.org:bad/path", "https://x.org\\untrusted"]:
            self.plan["sources"]["M"]["url"] = address
            with self.subTest(address=address), self.assertRaises(ValueError):
                slides.validate(self.plan)

    def test_rejects_misleading_or_ambiguous_chart_choices(self):
        chart = self.plan["slides"][2]["chart"]
        for scale in [[50, 100], [0, 58], [0, True], [0, "100"], [100, 0], [0, float("inf")]]:
            chart["scale"] = scale
            with self.subTest(scale=scale), self.assertRaisesRegex(ValueError, "scale"):
                slides.validate(self.plan)
        chart["scale"] = [0, 100]
        for name in ["missing", "2×"]:
            chart["emphasis"] = name
            chart["values"].append(["2×", 50])
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "emphasis"):
                slides.validate(self.plan)

    def test_non_existent_sources_crowding_and_ambiguous_layouts_fail_before_save(self):
        for index, changes in [
            (0, {"focus": {**self.plan["slides"][0]["focus"], "id": "!!Private name"}}),
            (1, {"focus": {**self.plan["slides"][1]["focus"], "value": "1234567\n"}}),
            (1, {"points": ["Dense paragraph " * 100]}),
            (2, {"quote": self.plan["slides"][3]["quote"]}),
            (3, {"quote": {"text": "Fragment", "location": "0:24", "source": "absent"}}),
            (3, {"quote": {"text": "Fragment", "source": "M"}}),
            (3, {"points": ["Unrelated material"]}),
        ]:
            with self.subTest(index=index, changes=changes), self.assertRaises(ValueError):
                plan = deepcopy(self.plan)
                plan["slides"][index].update(changes)
                slides.validate(plan)

    def test_new_decks_discard_template_identity_and_report_actual_counts(self):
        from pptx import Presentation

        self.plan["slides"].insert(0, {"title": "Workshop", "points": ["Example"] * 26})
        before = datetime.now(timezone.utc).replace(tzinfo=None, microsecond=0)
        buffer, count = slides.render(slides.validate(self.plan), "morph")
        deck = Presentation(buffer)
        props = deck.core_properties
        self.assertEqual((props.author, props.last_modified_by), ("", ""))
        self.assertGreaterEqual(props.created, before)
        self.assertEqual(props.modified, props.created)
        self.assertEqual(props.language, "en")
        self.assertGreater(count, 7)
        with ZipFile(buffer) as package:
            self.assertNotIn("docProps/thumbnail.jpeg", package.namelist())
            self.assertNotIn(b"/thumbnail", package.read("_rels/.rels"))
            app = ET.fromstring(package.read("docProps/app.xml"))
            self.assertEqual(app.findtext("{*}Application"), "python-pptx")
            self.assertEqual(app.findtext("{*}PresentationFormat"), "Widescreen")
            self.assertEqual(int(app.findtext("{*}Slides")), len(deck.slides))
            self.assertEqual(int(app.findtext("{*}Notes")), sum(s.has_notes_slide for s in deck.slides))

    def test_motion_modes_are_explicit_and_leave_other_slides_static(self):
        from pptx import Presentation

        for mode, info in [
            ("none", None),
            ("fade", {"effect": "fade", "duration_ms": 400, "fallback": "fade"}),
            ("morph", {"effect": "morph", "option": "byObject", "duration_ms": 850, "fallback": "fade"}),
        ]:
            with self.subTest(mode=mode):
                package, count = slides.render(slides.validate(self.plan), mode)
                report = inspect_file(package)["slides"]
                self.assertEqual(count, 6)
                self.assertEqual([s["transition_info"] for s in report], [None, None, info, None, None, None])
                self.assertEqual(report[2]["morph_pairs"], {"!!Delayed": "candidate"})
                reopened = Presentation(package)
                self.assertEqual(shapes(reopened.slides[2])["!!Delayed"].text, "53%")
                self.assertEqual(shapes(reopened.slides[3])["Exhibit"].chart.series[0].values[2], 53)
                self.assertIn("https://doi.org/", reopened.slides[2].notes_slide.notes_text_frame.text)

    def test_focus_matching_uses_final_slide_numbers_after_continuations(self):
        self.plan["slides"].insert(0, {"title": "Workshop", "points": ["Example"] * 26})
        package, _ = slides.render(slides.validate(self.plan), "morph")
        entries = inspect_file(package)["slides"]
        targets = [s for s in entries if s["has_transition"]]
        self.assertEqual(len(targets), 1)
        self.assertGreater(targets[0]["slide"], 4)
        self.assertEqual(targets[0]["morph_pairs"], {"!!Delayed": "candidate"})

    def test_missing_or_semantically_inconsistent_pairs_are_rejected(self):
        first, second = self.plan["slides"][:2]
        for change in [{"id": "Other"}, {"value": "54%"}, {"source": "Other"}]:
            plan = deepcopy(self.plan)
            plan["sources"]["Other"] = plan["sources"]["M"]
            plan["slides"][1]["focus"].update(change)
            with self.subTest(change=change), self.assertRaises(ValueError):
                slides.render(slides.validate(plan), "morph")
        for entries in [[first, first], [second, second], [first, {"title": "Interlude"}, second]]:
            plan = {**self.plan, "slides": entries}
            with self.assertRaises(ValueError):
                slides.render(slides.validate(plan), "fade")
