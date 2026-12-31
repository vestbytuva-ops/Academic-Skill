"""Reopen the actual PowerPoint package. Test lesson navigation, timing and calculated displays."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from pptx import Presentation

SKILL = Path(__file__).resolve().parents[1] / "skills/academic-skill"
with patch.object(sys, "path", [str(SKILL / "scripts"), *sys.path]):
    import check_slides
    import lag_fagpresentasjon as builder
    from lesson_slides import guiding_motion


def read_plan():
    return json.loads((SKILL / "assets/code/search-talk.json").read_text(encoding="utf-8"))


def shapes(deck, page):
    return {shape.name: shape for shape in deck.slides[page - 1].shapes}


def xml(archive, page):
    return ET.fromstring(archive.read(f"ppt/slides/slide{page}.xml"))


class LessonSlides(unittest.TestCase):
    def setUp(self):
        self.plan = read_plan()

    def render(self, mode="guided"):
        saved, count = builder.render(builder.validate(self.plan), mode)
        deck = Presentation(saved)
        self.assertEqual(len(deck.slides), count)
        self.assertEqual(check_slides.audit(deck)["issues"], [])
        return saved, deck

    def test_real_links_survive_motion_and_return_to_relevant_questions(self):
        for mode in ("guided", "none"):
            saved, deck = self.render(mode)
            self.assertEqual(len(deck.slides), 11)
            for page, name, destination in [(2, "Choice 1", 3), (2, "Choice 2", 4), (3, "Jump", 2),
                                            (7, "Jump", 4), (8, "Choice 1", 9), (8, "Choice 2", 10),
                                            (9, "Jump", 8), (10, "Jump", 2)]:
                linked = shapes(deck, page)[name].click_action.target_slide
                self.assertEqual(linked.slide_id, deck.slides[destination - 1].slide_id)
            with ZipFile(saved) as pkg:
                for page in range(1, 12):
                    root = xml(pkg, page)
                    self.assertEqual(root.find("{*}timing") is not None,
                                     mode == "guided" and page in (4, 5, 6, 9))
                    self.assertEqual(root.find(".//{*}morph") is not None, mode == "guided" and page in (5, 6))
            shapes(deck, 2)["Choice 1"].click_action.target_slide = None
            self.assertIn("invalid_lesson_link", [v["problem"] for v in check_slides.audit(deck)["issues"]])

    def test_computed_values_match_a_hand_trace_and_the_click_reveals_the_rule(self):
        saved, deck = self.render()
        with ZipFile(saved) as pkg:
            for page, (mid, predicate, update) in enumerate([(3, "4 ≥ 4", "hi = 3"), (1, "4 ≥ 4", "hi = 1"),
                                                              (0, "2 < 4", "lo = 1")], 4):
                parts = shapes(deck, page)
                self.assertEqual(parts["!!Probe"].left, parts[f"Value {mid}"].left)
                self.assertEqual(parts["Search test"].text, predicate)
                self.assertEqual(parts["Search update"].text, update)
                timing = xml(pkg, page).find("{*}timing")
                effects = timing.findall(".//{*}cTn[@presetID]")
                self.assertEqual([x.get("nodeType") for x in effects], ["clickEffect", "afterEffect", "withEffect"])
                self.assertEqual([int(x.find(".//{*}spTgt").get("spid")) for x in effects],
                                 [parts[name].shape_id for name in ("Search test", "Search update", "Reason")])
                self.assertTrue(deck.slides[page - 1].notes_slide.notes_text_frame.text.strip())
        parts["Value 0"].text = "Edited"
        self.assertEqual(parts["Value 0"].text, "Edited")

    def test_never_pair_different_data_or_a_skipped_step(self):
        self.plan["slides"][3]["layout"]["target"] = 3
        saved, _ = self.render()
        with ZipFile(saved) as pkg:
            for page in (5, 6):
                self.assertIsNone(xml(pkg, page).find(".//{*}morph"))
        del self.plan["slides"][3]
        saved, _ = self.render()
        with ZipFile(saved) as pkg:
            self.assertIsNone(xml(pkg, 5).find(".//{*}morph"))

    def test_paginated_text_cannot_displace_destinations_or_effects(self):
        self.plan["slides"].insert(1, {"title": "Extra example", "points": ["A short line."] * 28})
        saved, deck = self.render()
        self.assertGreater(len(deck.slides), 12)
        linked = shapes(deck, 2)["Choice 2"].click_action.target_slide
        self.assertEqual(linked.shapes.title.text, self.plan["slides"][3]["title"])
        number = list(deck.slides).index(linked) + 1
        with ZipFile(saved) as pkg:
            self.assertIsNotNone(xml(pkg, number + 1).find(".//{*}morph"))
            self.assertIsNone(xml(pkg, 5).find("{*}timing"))

    def test_reject_broken_navigation_or_fabricated_traces(self):
        for update in [{"values": [3, 2, 1]}, {"values": [0]}, {"target": True}, {"step": 0},
                       {"step": 4}, {"step": False}, {"mid": 2}, {"target": -100}]:
            plan = deepcopy(self.plan)
            plan["slides"][2]["layout"].update(update)
            with self.subTest(update=update), self.assertRaises(ValueError):
                builder.validate(plan)
        for target in ("", "https://example.org", "valg", "bad", "steg1"):
            plan = deepcopy(self.plan)
            plan["slides"][0]["layout"]["options"][0]["target"] = target
            with self.subTest(target=target), self.assertRaises(ValueError):
                builder.validate(plan)
        self.plan["slides"][1]["id"] = "valg"
        with self.assertRaises(ValueError):
            builder.validate(self.plan)

    def test_themes_and_alternative_reading_direction(self):
        self.plan["theme"] = "journal"
        self.plan["direction"] = "rtl"
        _, deck = self.render()
        self.assertEqual(shapes(deck, 1)["Title"].text_frame.paragraphs[0].font.name, "Georgia")
        self.assertGreater(shapes(deck, 2)["Question"].left, shapes(deck, 2)["Choice 1"].left)
        self.assertLess(shapes(deck, 4)["Value 0"].left, shapes(deck, 4)["Value 1"].left)

    def test_progressive_reveals_have_one_click_per_move_and_honour_reading_direction(self):
        plan = {2: {"layout": {"kind": "timeline", "events": [{}, {}, {}]}},
                4: {"layout": {"kind": "process", "stages": [{}, {}, {}]}},
                5: {"layout": {"kind": "case"}}}
        actions = guiding_motion(plan, rtl=True)
        for page, (effects, transition) in actions.items():
            self.assertIsNone(transition)
            self.assertEqual(sum(effect.start == "on-click" for effect in effects), 2, page)
        self.assertEqual(actions[4][0][0].effect, "wipe-from-right")
        with self.assertRaises(ValueError):
            guiding_motion({2: {"points": ["text"]}})

    def test_close_reading_preserves_every_character_and_has_one_verbatim_highlight(self):
        self.plan = builder.read_json(SKILL / "assets/research/close-reading.json")
        _, deck = self.render()
        self.assertEqual(deck.core_properties.language, "nn")
        for page in (4, 5, 6):
            passage = shapes(deck, page)["Excerpt"]
            original = self.plan["slides"][page - 2]["quote"]
            self.assertEqual(passage.text, original["text"])
            runs = passage.text_frame.paragraphs[0].runs
            self.assertEqual([r.text for r in runs if r.font.underline and r.font.bold], [original["emphasis"]])
        choice = shapes(deck, 3)
        for i in (1, 2):
            destination = choice[f"Choice {i}"].click_action.target_slide
            self.assertIn("Exhibit source", {shape.name for shape in destination.shapes})
        for part in ("", "missing", "e"):
            self.plan["slides"][2]["quote"]["emphasis"] = part
            with self.assertRaises(ValueError):
                builder.validate(self.plan)

    def test_examples_match_their_source_and_powerpoint_receipts(self):
        base = SKILL.parents[1] / "docs/lessons"
        for name, plan in (("reading", "research/close-reading.json"), ("search", "code/search-talk.json")):
            saved = base / (name + ".pptx")
            deck = Presentation(saved)
            data = builder.validate(builder.read_json(SKILL / "assets" / plan))
            rebuilt = builder.build(data)
            digest = hashlib.sha256(saved.read_bytes()).hexdigest()
            report = check_slides.audit(deck)
            check_slides.include_measurements(report, deck, builder.read_json(base / (name + "-bounds.json")), digest)
            self.assertEqual(report["issues"], [])
            native = builder.read_json(base / (name + "-native.json"))
            self.assertEqual(native["sha256"], digest)
            self.assertEqual(len(deck.slides), len(rebuilt.slides))
            actual_links = []
            for page, (actual, expected) in enumerate(zip(deck.slides, rebuilt.slides), 1):
                def content(slide):
                    return [(s.name, s.text if s.has_text_frame else [c.text for c in s.table.iter_cells()])
                            for s in slide.shapes]
                self.assertEqual(content(actual), content(expected))
                if expected.has_notes_slide:
                    self.assertEqual(actual.notes_slide.notes_text_frame.text, expected.notes_slide.notes_text_frame.text)
                for shape in actual.shapes:
                    if shape.name == "Jump" or shape.name.startswith("Choice "):
                        target = list(deck.slides).index(shape.click_action.target_slide) + 1
                        actual_links.append({"page": page, "name": shape.name, "target": target})
            self.assertEqual(actual_links, native["links"])
            self.assertEqual(len(native["effects"]), 10 if name == "search" else 4)
            self.assertEqual([t["page"] for t in native["transitions"]], [5, 6] if name == "search" else [])
            with ZipFile(saved) as package:
                self.assertIsNone(package.testzip())
                props = ET.fromstring(package.read("docProps/core.xml"))
                self.assertFalse(any(props.findtext("{*}" + key) for key in ("creator", "lastModifiedBy")))
                for part in package.namelist():
                    self.assertNotIn("vbaproject", part.lower())
                    if part.endswith(".rels"):
                        self.assertTrue(all(r.get("TargetMode") != "External"
                                            for r in ET.fromstring(package.read(part))))
