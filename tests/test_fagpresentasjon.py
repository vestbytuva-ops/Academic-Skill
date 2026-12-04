"""Reopen the academic slide example and check editable evidence and attribution."""

from importlib import util
from io import BytesIO
import json
from pathlib import Path
import unittest
from zipfile import ZipFile


SKILL = Path(__file__).resolve().parents[1] / "skills/academic-skill"
SPEC = util.spec_from_file_location("slides", SKILL / "scripts/lag_fagpresentasjon.py")
slides = util.module_from_spec(SPEC)
SPEC.loader.exec_module(slides)


@unittest.skipUnless(util.find_spec("pptx"), "requires optional python-pptx")
class AcademicSlides(unittest.TestCase):
    def setUp(self):
        self.plan = json.loads((SKILL / "assets/fagpresentasjon.json").read_text(encoding="utf-8"))

    def test_chart_notes_and_citations_in_the_saved_deck(self):
        from pptx import Presentation

        result = BytesIO()
        slides.build(slides.validate(self.plan)).save(result)
        deck = Presentation(result)
        findings = deck.slides[2]
        shapes = {shape.name: shape for shape in findings.shapes}
        chart = shapes["Exhibit"].chart
        self.assertEqual(chart.series[0].values, (12, 8))
        self.assertEqual(chart.category_axis.axis_title.text_frame.text, "Dag")
        self.assertEqual(chart.value_axis.axis_title.text_frame.text, "Registrerte besøk")
        self.assertEqual(shapes["Exhibit source"].text, "Fiktiv observasjonslogg, tabell 1")
        self.assertIn("Tid 65 s", findings.notes_slide.notes_text_frame.text)
        self.assertIn("Øvingsdatasett", deck.slides[-1].shapes[1].text)
        with ZipFile(result) as package:
            self.assertTrue(any(name.startswith("ppt/embeddings/") and name.endswith(".xlsx")
                                for name in package.namelist()))

    def test_rejects_an_unknown_chart_source(self):
        self.plan["slides"][1]["chart"]["source"] = "unknown"
        with self.assertRaisesRegex(ValueError, "unknown source"):
            slides.validate(self.plan)
