"""Preserve the literal multilingual content of the rendered regression plans."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import json

from pptx import Presentation

from tools.slide_trials import PLANS, exercise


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
