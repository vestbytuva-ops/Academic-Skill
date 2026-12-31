"""Reopen generated slide layouts and check editable objects, reading order and attribution."""
from copy import deepcopy
from io import BytesIO
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from pptx import Presentation

SKILL = Path(__file__).resolve().parents[1] / "skills/academic-skill"
with patch.object(sys, "path", [str(SKILL / "scripts"), *sys.path]):
    import lag_fagpresentasjon as slides


def plan_for(entry):
    return {
        "title": "Study", "language": "en", "theme": "editorial",
        "sources": {"Log": {"short": "Pilot log", "reference": "Synthetic class pilot."}},
        "slides": [entry],
    }


def saved(plan):
    data, count = slides.render(slides.validate(plan))
    deck = Presentation(data)
    assert count == len(deck.slides)
    return deck


def shapes(slide):
    return {shape.name: shape for shape in slide.shapes}


class DeckLanguages(unittest.TestCase):
    def setUp(self):
        self.plan = plan_for({"title": "結果", "points": ["調査結果を確認する。"] * 15,
                              "citations": ["Log"], "seconds": 20})
        self.plan.update(language="ja-JP", title="調査", labels={
            "source": "出典", "sources": "出典", "duration": "時間",
            "continued": "続き", "references": "参考文献"})

    def test_user_supplied_labels_follow_the_citation_and_overflow_pages(self):
        deck = saved(self.plan)
        self.assertEqual(deck.core_properties.language, "ja-JP")
        self.assertEqual(shapes(deck.slides[2])["Title"].text, "結果 (続き)")
        self.assertEqual(shapes(deck.slides[2])["Citations"].text, "出典 · Pilot log")
        self.assertEqual(shapes(deck.slides[-1])["Title"].text, "参考文献")
        self.assertEqual(deck.slides[1].notes_slide.notes_text_frame.text, "時間 20 s")
        points = [s.text for page in deck.slides for s in page.shapes if s.name == "Main points"]
        self.assertEqual("\n".join(points).splitlines(), self.plan["slides"][0]["points"])

    def test_right_to_left_is_explicit_and_keeps_the_original_string(self):
        self.plan.update(language="ar", direction="rtl", title="من أكمل المهمة؟",
                         labels={"source": "المصدر", "sources": "المصادر", "duration": "الوقت",
                                 "continued": "تابع", "references": "المراجع"})
        self.plan["slides"] = [{"title": "المشاركون", "points": ["شارك 24 شخصًا."]}]
        title = shapes(saved(self.plan).slides[0])["Title"]
        self.assertEqual(title.text, self.plan["title"])
        props = title.text_frame.paragraphs[0]._p.pPr
        self.assertEqual((props.get("rtl"), props.get("algn"), props.defRPr.get("lang")), ("1", "r", "ar"))

    def test_partial_translations_and_invalid_metadata_never_fall_back_silently(self):
        for patch_data in [{"labels": {"duration": "Time"}}, {"language": "en/uk"}, {"direction": 1}]:
            with self.subTest(patch=patch_data), self.assertRaises(ValueError):
                slides.validate({**self.plan, **patch_data})
