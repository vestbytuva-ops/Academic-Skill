"""Small synthetic sources. All checks run locally without real student documents."""
from copy import deepcopy
import json
import subprocess
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/academic-skill/scripts"
with patch.object(sys, "path", [str(SCRIPTS), *sys.path]):
    import scan_evidence as scans
    import local_ocr as ocr
    import scan_source as command
    import sjekk_forskningslogg as ledger
    import dybdesok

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

TSV = ("level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext\n"
       "4\t1\t1\t1\t1\t0\t3\t5\t68\t14\t-1\t\n"
       "5\t1\t1\t1\t1\t1\t3\t5\t20\t14\t90\tMål\n"
       "5\t1\t1\t1\t1\t2\t25\t5\t34\t14\t30\t−1,5\n")


class LocalOCR(unittest.TestCase):
    def test_skip_non_words_and_keep_original_sign_and_coordinates(self):
        words = ocr.tsv_words(TSV)
        self.assertEqual(len(words), 2)
        self.assertEqual(words[1]["text"], "−1,5")
        self.assertEqual(words[1]["box"], [25, 5, 59, 19])
        for value in ("-1", "nan", "101"):
            with self.assertRaises(ValueError):
                ocr.tsv_words(TSV.replace("\t90\t", "\t" + value + "\t"))
        with self.assertRaises(ValueError):
            ocr.recognize(Path("crop.png"), "tesseract", "../../lang", None)

    def test_missing_low_and_no_ocr_never_clear_the_review(self):
        from PIL import Image
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            source = folder / "only.png"
            Image.new("RGB", (120, 100), "white").save(source)
            data = scans.extract_regions(source, PLAN, folder)
            with patch.object(ocr, "recognize", return_value=(ocr.tsv_words(TSV), "nor")) as engine:
                off = ocr.annotate(deepcopy(data), folder, "none", None)
                engine.assert_not_called()
                self.assertIsNone(off["pages"][0]["confidence"])
                page = ocr.annotate(deepcopy(data), folder, "tesseract", "nor")["pages"][0]
                self.assertEqual((page["confidence"], page["scored_words"]), (60.0, 2))
                self.assertEqual(page["regions"][0]["ocr_status"], "needs_visual_review")
                self.assertNotIn("quote", page["regions"][0])
                engine.side_effect = OSError("private path")
                page = ocr.annotate(deepcopy(data), folder, "tesseract", "nor")["pages"][0]
                self.assertEqual(page["regions"][0]["ocr_status"], "unavailable_or_failed")
                self.assertNotIn("private path", str(page))

    def test_windows_coordinates_retain_deskew_angle_and_unknown_confidence(self):
        payload = {"angle": 2, "words": [{"line": "1", "box": [3, 10, 21, 22], "text": "blå"}]}
        reading, = ocr.windows_words(payload)
        self.assertIsNone(reading["confidence"])
        self.assertEqual((reading["angle"], reading["text"]), (2, "blå"))
        payload["words"][0]["box"] = [-3, 10, 21, 22]
        with self.assertRaises(ValueError):
            ocr.windows_words(payload)

class ScanCommand(unittest.TestCase):
    def test_failed_extraction_keeps_private_crops_out_of_destination_and_permits_retry(self):
        from PIL import Image
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            source, output = root / "source.png", root / "trial"
            Image.new("RGB", (200, 100), "white").save(source)
            with patch.object(ocr, "annotate", side_effect=ValueError("bad input")):
                with self.assertRaises(ValueError):
                    command.collect(source, PLAN, output)
            self.assertEqual(list(root.iterdir()), [source])
            self.assertEqual(command.collect(source, PLAN, output)["crops"], 1)
            self.assertTrue((output / "region-001.png").is_file())

    def test_invalid_machine_boxes_and_incomplete_rows_are_rejected(self):
        for value in (float("inf"), 1e310, True, 0):
            with self.assertRaises(ValueError):
                ocr.windows_words({"words": [{"box": [0, 0, value, 10], "text": "1", "line": 1}]})
        with self.assertRaises(ValueError):
            ocr.tsv_words(TSV.splitlines()[0] + "\n5\t1")

    def test_default_command_does_not_start_ocr_or_echo_source_material(self):
        from PIL import Image
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            source, plan, output = root / "secret.png", root / "plan.json", root / "work"
            Image.new("RGB", (1000, 600), "white").save(source)
            plan.write_text(json.dumps(PLAN), encoding="utf-8")
            cmd = [sys.executable, "-B", str(SCRIPTS / "scan_source.py"), source, "--plan", plan, "--output", output]
            run = subprocess.run(cmd, cwd=root, capture_output=True, check=True)
            self.assertNotIn(b"secret", run.stdout)
            self.assertEqual(json.loads(run.stdout)["regions_with_ocr"], 0)
            self.assertEqual(command.read_json(output / "scan.json")["engine_requested"], "none")
            self.assertEqual(subprocess.run(cmd, cwd=root, capture_output=True).returncode, 2)

    def test_recognition_output_never_prefills_the_reader_form(self):
        from PIL import Image
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            source, output = root / "image.png", root / "private"
            Image.new("RGB", (200, 100), "white").save(source)
            with patch.object(ocr, "recognize", return_value=(ocr.tsv_words(TSV), "nb")):
                stats = command.collect(source, PLAN, output, engine="windows")
            self.assertEqual(stats["regions_with_ocr"], 1)
            self.assertTrue(stats["requires_visual_review"])
            form = command.read_json(output / "review-form.json")
            self.assertEqual(form["regions"][0]["excerpt"], "")
            self.assertNotIn("−1,5", str(form))
            self.assertIn("denominator", form["regions"][0]["checks"])

    def test_manual_fallback_remains_usable_without_image_software(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            source, output = root / "example.png", root / "local"
            source.write_bytes(b"stand-in")
            with patch.object(scans, "read_image", side_effect=ImportError):
                result = command.collect(source, PLAN, output, engine="windows")
            self.assertEqual(result["crops"], 0)
            region = command.read_json(output / "scan.json")["pages"][0]["regions"][0]
            self.assertEqual(region["ocr_status"], "no_crop")
            self.assertEqual(region["method"], "manual")

class ReaderReview(unittest.TestCase):
    def setUp(self):
        from PIL import Image
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.source = self.root / "source.png"
        Image.new("RGB", (200, 100), "white").save(self.source)
        command.collect(self.source, PLAN, self.root / "scan")
        self.report = command.read_json(self.root / "scan/scan.json")
        self.form = command.read_json(self.root / "scan/review-form.json")
        self.row = self.form["regions"][0]
        self.row.update(excerpt="−1,5", visually_checked=True)
        self.row["checks"] = {name: "Synthetic observation" for name in scans.KINDS["table"]}

    def finish(self):
        return scans.finalize(self.source, self.report, self.form)

    def test_sign_region_and_page_must_all_match_the_readers_actual_entry(self):
        result = self.finish()
        reader = scans.ReviewedScan(result, "Pilot")
        self.assertEqual(reader.locate("−1,5", 1, "TableA")["status"], "exact")
        self.assertEqual(reader.locate("1,5", 1, "TableA")["status"], "different_reading")
        self.assertEqual(reader.locate("−1,5", 2, "TableA")["status"], "wrong_page")
        self.assertEqual(reader.locate("−1,5", 1, "TableB")["status"], "unreviewed_region")
        self.assertNotIn("words", result["regions"][0])
        with self.assertRaises(ValueError):
            scans.ReviewedScan(self.report, "Pilot")

    def test_completed_reading_cannot_silently_change_during_handoff(self):
        reading = self.finish()
        reading["regions"][0]["excerpt"] = "1,5"
        with self.assertRaisesRegex(ValueError, "changed"):
            scans.ReviewedScan(reading, "Pilot")
        self.row["excerpt"] = "1,5"
        fresh = scans.ReviewedScan(self.finish(), "Pilot")
        self.assertEqual(fresh.locate("1,5", 1, "TableA")["status"], "exact")

    def test_machine_text_incomplete_or_changed_origins_do_not_count(self):
        self.row["visually_checked"] = False
        with self.assertRaises(ValueError):
            self.finish()
        self.row["visually_checked"] = True
        self.row["checks"]["denominator"] = " "
        with self.assertRaises(ValueError):
            self.finish()
        self.row["checks"]["denominator"] = "Invited count"
        original = deepcopy(self.report)
        self.report["pages"][0]["regions"][0]["box"][0] = 0
        with self.assertRaises(ValueError):
            self.finish()
        self.report = original
        self.source.write_bytes(b"different")
        with self.assertRaises(ValueError):
            self.finish()

    def test_visual_evidence_must_bind_a_completed_review_to_unlock_the_claim(self):
        source = {"id": "Pilot", "title": "Local sheet", "locator": "Page iv", "access": "excerpt",
                  "supplied": True, "role": "primary", "origins": ["Cohort"]}
        item = {"source": "Pilot", "page": 1, "region": "TableA", "location": "Table 1, change",
                "assessment": "supports", "quote": "−1,5"}
        book = {"question": "Change?", "sources": [source], "searches": [],
                "claims": [{"id": "A", "text": "Change was negative.", "evidence": [item]}]}
        output = self.root / "checked.json"
        output.write_text(json.dumps(self.finish()), encoding="utf-8")
        bound = [("Pilot", output)]
        result = ledger.report(book, bindings=bound)
        self.assertTrue(result["matches"][0]["manual_reading"])
        self.assertNotIn("Synthetic observation", str(result))
        self.assertNotIn("−1,5", str(result))
        claim = dybdesok.investigate(book, bindings=bound)["claims"][0]
        self.assertEqual(claim["state"], "reported_support")
        unbound = dybdesok.investigate(book)["claims"][0]
        self.assertIn("check_passage", unbound["actions"])
        item["quote"] = "1,5"
        self.assertEqual(dybdesok.investigate(book, bindings=bound)["claims"][0]["state"], "unresolved")
        with self.assertRaises(ValueError):
            ledger.report(book, bindings=[("Pilot", self.root / "scan/scan.json")])

    def test_scan_review_cli_exposes_scope_and_rejects_ocr_as_final_evidence(self):
        completed, output = self.root / "manual.json", self.root / "reviewed.json"
        completed.write_text(json.dumps(self.form), encoding="utf-8")
        args = [sys.executable, "-B", "-S", str(SCRIPTS / "scan_source.py"), self.source,
                "--finalize", self.root / "scan/scan.json", "--review", completed, "--output", output]
        result = subprocess.run(args, cwd=self.root, check=True, capture_output=True)
        self.assertEqual(json.loads(result.stdout), {"manual_readings": 1})
        book = {"question": "Source?", "sources": [{"id": "Pilot", "title": "Example", "locator": "iv",
                "access": "excerpt"}], "claims": [{"id": "A", "text": "A decrease.", "evidence": [
                    {"source": "Pilot", "region": "TableA", "page": 1, "quote": "−1,5",
                     "location": "Row 2", "assessment": "supports"}]}]}
        local = self.root / "ledger.json"
        local.write_text(json.dumps(book), encoding="utf-8")
        run = subprocess.run([sys.executable, "-B", "-S", str(SCRIPTS / "sjekk_forskningslogg.py"),
                              local, "--source", "Pilot", output], cwd=self.root, capture_output=True)
        self.assertIn(b"original image was not reopened", run.stdout)
        self.assertIn(b"exact", run.stdout)

class SyntheticStudy(unittest.TestCase):
    def test_image_only_page_and_interleaved_text_need_different_checks(self):
        from tools import scan_trial
        from pypdf import PdfReader
        with TemporaryDirectory() as folder:
            target = Path(folder) / "study.pdf"
            scan_trial.build(target)
            plan = command.read_json(SCRIPTS.parent / "assets/research/scan-plan.json")
            pages = scans.plan_regions(plan)[-1]
            self.assertEqual(scans.classify(target, pages), {1: [], 2: ["no_text"]})
            first, second = PdfReader(target).pages
            self.assertIn("−1.5", first.extract_text())
            self.assertLess(first.extract_text().index("Outcome"), first.extract_text().index("We invited"))
            self.assertEqual(len(second.images), 1)
            self.assertFalse(second.extract_text())
            self.assertEqual([r["kind"] for r in pages[1]], ["passage", "passage", "table"])
            self.assertEqual(pages[2][0]["kind"], "figure")
            with self.assertRaises(FileExistsError):
                scan_trial.build(target)
