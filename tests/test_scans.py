"""Small synthetic sources. All checks run locally without real student documents."""
from copy import deepcopy
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/academic-skill/scripts"
with patch.object(sys, "path", [str(SCRIPTS), *sys.path]):
    import scan_evidence as scans

PLAN = {"source": "Pilot", "language": "nb-NO", "regions": [
    {"id": "TableA", "kind": "table", "label": "Tabell 1", "page": 1,
     "printed": "iv", "box": [1000, 500, 9000, 8000]}]}


class RegionPlans(unittest.TestCase):
    def test_box_rounds_outward_and_holds_both_page_numbers(self):
        key, locale, pages = scans.plan_regions(PLAN)
        self.assertEqual((key, locale), ("Pilot", "nb-NO"))
        self.assertEqual(pages[1][0]["printed"], "iv")
        self.assertEqual(scans.pixels(pages[1][0]["box"], 101, 1001), [10, 50, 91, 801])
        self.assertIn("denominator", scans.KINDS["table"])
        self.assertIn("direction", scans.KINDS["figure"])

    def test_ambiguous_selection_and_embedded_paths_are_rejected(self):
        for wrong in ({"page": 0}, {"page": True}, {"id": ".."}, {"kind": "spreadsheet"},
                      {"printed": 3}, {"path": "external"}, {"approved": True},
                      {"box": [0, 1, 1, 10001]}, {"box": [0, 1, 1, 1]}, {"box": [0, False, 2, 3]}):
            region = {**PLAN["regions"][0], **wrong}
            with self.subTest(wrong=wrong), self.assertRaises(ValueError):
                scans.plan_regions({**PLAN, "regions": [region]})
        with self.assertRaises(ValueError):
            scans.plan_regions({**PLAN, "regions": PLAN["regions"] * 2})

    def test_selected_pdf_page_and_blank_page_are_never_conflated(self):
        from reportlab.pdfgen.canvas import Canvas
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "lab.pdf"
            canvas = Canvas(str(path))
            canvas.drawString(50, 750, "Partial source")
            canvas.showPage()
            canvas.showPage()
            canvas.save()
            digest = scans.fingerprint(path)
            self.assertEqual(scans.classify(path, [1, 2]), {1: [], 2: ["no_text"]})
            with self.assertRaises(ValueError):
                scans.classify(path, [3])
            with patch.dict(sys.modules, {"pypdf": None}):
                self.assertEqual(scans.classify(path, [2]), {2: ["pdf_reader_unavailable"]})
            self.assertEqual(scans.fingerprint(path), digest)
