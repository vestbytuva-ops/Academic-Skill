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

class VisualRegions(unittest.TestCase):
    def setUp(self):
        from PIL import Image, PngImagePlugin
        area = TemporaryDirectory()
        self.addCleanup(area.cleanup)
        self.root = Path(area.name)
        self.source = self.root / "private-name.png"
        metadata = PngImagePlugin.PngInfo()
        metadata.add_text("Author", "private identity")
        with Image.new("RGB", (100, 200), "white") as image:
            image.putpixel((10, 10), (20, 17, 66))
            image.save(self.source, pnginfo=metadata)

    def test_crop_bounds_pixel_values_and_metadata_are_independent_of_source_name(self):
        from PIL import Image
        digest = scans.fingerprint(self.source)
        result = scans.extract_regions(self.source, PLAN, self.root)
        page = result["pages"][0]
        region = page["regions"][0]
        self.assertEqual(region["pixels"], [10, 10, 90, 160])
        self.assertEqual(result["source_sha256"], digest)
        self.assertEqual(scans.fingerprint(self.source), digest)
        with Image.open(self.root / region["crop"]) as crop:
            self.assertEqual(crop.size, (80, 150))
            self.assertEqual(crop.getpixel((0, 0)), (20, 17, 66))
            self.assertNotIn("Author", crop.info)
        self.assertNotIn("private", str(result))
        with self.assertRaises(FileExistsError):
            scans.extract_regions(self.source, PLAN, self.root)

    def test_missing_pdf_renderer_leaves_a_manual_check_without_a_fabricated_crop(self):
        from reportlab.pdfgen.canvas import Canvas
        pdf = self.root / "lab.pdf"
        canvas = Canvas(str(pdf))
        canvas.showPage()
        canvas.save()
        page = scans.extract_regions(pdf, PLAN, self.root)["pages"][0]
        self.assertIn("renderer_unavailable", page["text_layer_warnings"])
        self.assertEqual(page["regions"][0]["method"], "manual")
        self.assertNotIn("crop", page["regions"][0])
        with self.assertRaises(ValueError):
            scans.extract_regions(pdf, PLAN, self.root, renderer=self.source)
        with self.assertRaises(ValueError):
            scans.program("pdftoppm", "pdftoppm")

    def test_multiframe_images_cannot_silently_drop_pages(self):
        from PIL import Image
        path = self.root / "book.tif"
        with Image.new("RGB", (8, 10)) as first:
            first.save(path, save_all=True, append_images=[first.copy()])
        with self.assertRaises(ValueError):
            scans.extract_regions(path, PLAN, self.root)
