"""Preserve the literal multilingual content of the rendered regression plans."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import json
import sys

from pptx import Presentation

from tools.slide_trials import PLANS, ROOT, SKILL, exercise

SCRIPTS = SKILL / "scripts"
EXAMPLES = ROOT / "docs/slides"


class SlideTrials(unittest.TestCase):
    def test_public_builder_and_audit_cover_multiple_scripts_and_real_continuation_slides(self):
        for name, source in PLANS.items():
            with self.subTest(name=name), TemporaryDirectory() as tmp:
                folder = Path(tmp) / "case"
                result = exercise(name, source, folder)
                self.assertFalse(result["rendered"])
                self.assertFalse(result["issues"])
                deck = Presentation(folder / "deck.pptx")
                plan = json.loads(source.read_text(encoding="utf-8"))
                self.assertEqual(deck.slides[0].shapes.title.text.splitlines(), plan["title"].splitlines())
                if name == "nn":
                    self.assertGreater(len(deck.slides), 3)
                    points = [s.text for slide in deck.slides for s in slide.shapes if s.name == "Main points"]
                    self.assertEqual("\n".join(points).splitlines(), plan["slides"][0]["points"])
                if name in {"ja", "ar"}:
                    shapes = {s.name: s for s in deck.slides[1].shapes}
                    self.assertEqual(shapes["Stage 1"].left > shapes["Stage 3"].left, name == "ar")
                    self.assertEqual(deck.slides[-1].shapes.title.text, plan["labels"]["references"])

class PublishedExamples(unittest.TestCase):
    def test_all_examples_keep_the_original_slide_text_native_evidence_and_notes(self):
        from zipfile import ZipFile
        from xml.etree import ElementTree as ET
        from PIL import Image
        from io import BytesIO
        import hashlib
        from unittest.mock import patch
        with patch.object(sys, "path", [str(SCRIPTS), *sys.path]):
            import check_slides
            import lag_fagpresentasjon as builder
            from animate_powerpoint import inspect_file

        def contents(deck):
            for slide in deck.slides:
                shapes = []
                for item in slide.shapes:
                    if item.has_text_frame:
                        shapes.append((item.name, item.text))
                    if item.has_table:
                        shapes.append([cell.text for cell in item.table.iter_cells()])
                    if item.has_chart:
                        shapes.append(list(item.chart.series[0].values))
                yield shapes, slide.notes_slide.notes_text_frame.text if slide.has_notes_slide else ""

        def review(package):
            with ZipFile(package) as archive:
                self.assertIsNone(archive.testzip())
                props = ET.fromstring(archive.read("docProps/core.xml"))
                for key in ("creator", "lastModifiedBy"):
                    self.assertFalse(props.findtext("{*}" + key))
                for part in archive.namelist():
                    self.assertNotIn("vbaproject", part.lower())
                    if part.endswith(".rels"):
                        self.assertTrue(all(r.get("TargetMode") != "External" for r in ET.fromstring(archive.read(part))))
                    if part.endswith(".xlsx"):
                        review(BytesIO(archive.read(part)))

        plan = builder.validate(builder.read_json(PLANS["route"]))
        expected = list(contents(builder.build(plan)))
        for name, mode in [("route-study", None), ("route-fade", "fade"), ("route-morph", "morph")]:
            source = EXAMPLES / (name + ".pptx")
            review(source)
            deck = Presentation(source)
            self.assertEqual(list(contents(deck)), expected)
            markers = inspect_file(source)["slides"]
            self.assertEqual([(s["slide"], s["transition_info"]["effect"]) for s in markers if s["has_transition"]],
                             [(3, mode)] if mode else [])
            if mode is None:
                results = check_slides.audit(deck)
                check_slides.include_measurements(results, deck, builder.read_json(EXAMPLES / "bounds.json"),
                                                  hashlib.sha256(source.read_bytes()).hexdigest())
                self.assertFalse(results["issues"])
                for n in range(1, len(expected) + 1):
                    with Image.open(EXAMPLES / f"slide-{n:02}.png") as image:
                        self.assertEqual(image.size, (1280, 720))
                        image.verify()

    def test_saved_motion_measurements_remain_replayable_offline(self):
        from tools.verify_morph import check_movement, MODES, TIMES
        for name in ("route", "paper"):
            data = json.loads((EXAMPLES / (name + "-motion.json")).read_text(encoding="utf-8"))
            frames = {m: {int(t): sample for t, sample in data["frames"][m].items()} for m in MODES}
            for mode in MODES:
                self.assertTrue(data["office"][mode]["reopened"])
                self.assertEqual(set(frames[mode]), set(TIMES))
            check_movement(frames)
