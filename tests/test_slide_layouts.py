"""Reopen generated slide layouts and check editable objects, reading order and attribution."""
from copy import deepcopy
from io import BytesIO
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

class ChartWorkbook(unittest.TestCase):
    def setUp(self):
        self.chart = {"category": "Route", "unit": "Minutes", "values": [["=1+1", 8], ["https://example.org", 6.5]],
                      "source": "Log", "location": "Table 1"}
        self.plan = plan_for({"title": "Time per task", "chart": self.chart})
        self.plan["sources"]["Log"]["url"] = "https://example.org/log?utm_source=chatgpt.com#page=4"

    def test_workbook_keeps_literal_labels_and_a_source_outside_the_chart_range(self):
        data, _ = slides.render(slides.validate(self.plan))
        with ZipFile(data) as package:
            parts = [name for name in package.namelist() if name.endswith(".xlsx")]
            self.assertEqual(len(parts), 1)
            chart = ET.fromstring(package.read("ppt/charts/chart1.xml"))
            formulas = [x.text for x in chart.findall(".//{*}f")]
            self.assertEqual(formulas, ["Sheet1!$B$1", "Sheet1!$A$2:$A$3", "Sheet1!$B$2:$B$3"])
            with ZipFile(BytesIO(package.read(parts[0]))) as wb:
                sheet = ET.fromstring(wb.read("xl/worksheets/sheet1.xml"))
                self.assertFalse(sheet.findall(".//{*}f"))
                self.assertFalse(sheet.findall(".//{*}hyperlink"))
                table = ET.fromstring(wb.read("xl/sharedStrings.xml"))
                strings = [node.text for node in table.findall(".//{*}t")]
                cells = {node.get("r"): node for node in sheet.findall(".//{*}c")}
                labels = {key: strings[int(c.findtext("{*}v"))] for key, c in cells.items() if c.get("t") == "s"}
                self.assertEqual(labels, {
                    "A1": "Route", "B1": "Minutes", "A2": "=1+1", "A3": "https://example.org",
                    "A5": "Synthetic class pilot. Table 1 https://example.org/log#page=4"})
                self.assertEqual([float(cells[k].findtext("{*}v")) for k in ("B2", "B3")], [8, 6.5])

    def test_fallback_alt_text_uses_the_original_category_unit_and_values(self):
        exhibit = shapes(saved(self.plan).slides[1])["Exhibit"]
        alt = exhibit._element.nvGraphicFramePr.cNvPr.get("descr")
        self.assertEqual(alt, "Route (Minutes). =1+1 8. https://example.org 6.5")
        self.assertEqual(exhibit.chart.series[0].values, (8, 6.5))

    def test_excessive_worksheet_strings_fail_before_any_label_is_cut(self):
        self.chart["values"][1][0] = "s" * 32768
        with self.assertRaisesRegex(ValueError, "worksheet"):
            saved(self.plan)

class ProcessDiagram(unittest.TestCase):
    def setUp(self):
        self.layout = {"kind": "process", "source": "Log", "location": "Figure 1", "stages": [
            {"value": "60", "label": "Invited", "to_next": "36 of the 60 invitees replied."},
            {"value": "36", "label": "Replied", "to_next": "24 respondents took the test."},
            {"value": "24", "label": "Timed"}]}
        self.plan = plan_for({"title": "Recruitment", "layout": self.layout, "notes": "Check the denominator."})

    def test_stages_are_native_and_follow_logical_order_in_both_directions(self):
        from pptx.enum.shapes import MSO_SHAPE
        for rtl in (False, True):
            self.plan["direction"] = "rtl" if rtl else "ltr"
            page = saved(self.plan).slides[1]
            parts = shapes(page)
            self.assertEqual(list(parts), ["Title", "Stage 1", "Stage label 1", "Link 1",
                                           "Stage 2", "Stage label 2", "Link 2", "Stage 3", "Stage label 3",
                                           "Exhibit source"])
            self.assertEqual(parts["Stage 1"].left > parts["Stage 3"].left, rtl)
            self.assertEqual(parts["Link 1"].auto_shape_type, MSO_SHAPE.LEFT_ARROW if rtl else MSO_SHAPE.RIGHT_ARROW)
            self.assertEqual(parts["Link 2"]._element.nvSpPr.cNvPr.get("descr"), "24 respondents took the test.")
            self.assertEqual(parts["Exhibit source"].text, "Pilot log, Figure 1")
            parts["Stage 3"].text = "23"
            self.assertEqual(parts["Stage 3"].text, "23")
            self.assertEqual(page.notes_slide.notes_text_frame.text, "Check the denominator.")

    def test_ambiguous_or_uncited_diagrams_fail_before_export(self):
        for change in [{"source": "Missing"}, {"location": ""}, {"stages": self.layout["stages"][:1]},
                       {"stages": self.layout["stages"][:2]}, {"kind": "other"}, {"ignored": "fact"}]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                slides.validate(plan_for({"title": "Result", "layout": {**self.layout, **change}}))
        for extra in [{"points": ["would vanish"]}, {"focus": {}}]:
            with self.assertRaises(ValueError):
                slides.validate(plan_for({"title": "Result", "layout": self.layout, **extra}))
        self.layout["stages"][1]["value"] = "測定結果"
        with self.assertRaisesRegex(ValueError, "shorten"):
            slides.validate(self.plan)

class ComparisonTable(unittest.TestCase):
    def setUp(self):
        self.layout = {"kind": "comparison", "source": "Log", "location": "Table 1",
                       "right_source": "Second", "right_location": "Table 2",
                       "alt": "B took 1.5 minutes less with the same 24 participants.", "align": "numbers",
                       "headers": ["Measure", "A", "B"],
                       "rows": [["Participants", "24", "24"], ["Minutes", "8.0", "6.5"]]}
        self.plan = plan_for({"title": "Timing", "layout": self.layout})
        self.plan["sources"]["Second"] = {"short": "Pilot follow-up", "reference": "Second table."}

    def test_both_sides_remain_attributed_and_every_cell_can_be_edited(self):
        deck = saved(self.plan)
        content = shapes(deck.slides[1])
        frame = content["Evidence comparison"]
        self.assertEqual(frame._element.nvGraphicFramePr.cNvPr.get("descr"), self.layout["alt"])
        source = content["Exhibit source"].text
        self.assertIn("A (Pilot log, Table 1)", source)
        self.assertIn("B (Pilot follow-up, Table 2)", source)
        self.assertNotIn("Citations", content)
        self.assertIn("Second table.", shapes(deck.slides[2])["Bibliography"].text)
        table = frame.table
        self.assertTrue(table.first_row)
        self.assertEqual([[cell.text for cell in row.cells] for row in table.rows],
                         [self.layout["headers"], *self.layout["rows"]])
        table.cell(1, 0).text, table.cell(2, 2).text = "People", "6.25"
        data = BytesIO()
        deck.save(data)
        edited = shapes(Presentation(data).slides[1])["Evidence comparison"].table
        self.assertEqual((edited.cell(1, 0).text, edited.cell(2, 2).text), ("People", "6.25"))

    def test_sides_need_distinct_headings_complete_rows_and_real_locators(self):
        for change in [{"right_source": "missing"}, {"right_location": ""}, {"headers": ["Who", "A", "a "]},
                       {"rows": [["Time", "only one side"]]}, {"alt": ""}, {"align": "guess"},
                       {"rows": self.layout["rows"] * 2}]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                slides.validate({**self.plan, "slides": [{"title": "Test", "layout": {**self.layout, **change}}]})

class ObservationTimeline(unittest.TestCase):
    def setUp(self):
        self.layout = {"kind": "timeline", "source": "Log", "location": "Methods",
                       "events": [{"when": "2026-11-02", "event": "Collect baseline times."},
                                  {"when": "2026-11-04", "event": "Hold the practice session."},
                                  {"when": "2026-12-04", "event": "Measure transfer."}]}
        self.plan = plan_for({"title": "Follow-up", "layout": self.layout})

    def test_local_time_labels_and_equal_spacing_have_no_implied_duration_scale(self):
        self.layout["events"][1]["when"] = "練習日"
        content = shapes(saved(self.plan).slides[1])
        self.assertEqual(list(content), ["Title", "When 1", "Event 1", "When 2", "Event 2", "When 3",
                                         "Event 3", "Exhibit source"])
        self.assertEqual(content["When 2"].text, "練習日")
        self.assertEqual(content["Event 3"].text, "Measure transfer.")
        for n in (1, 2, 3):
            self.assertEqual(content[f"When {n}"].top, content[f"Event {n}"].top)
        self.assertLess(content["Event 3"].top + content["Event 3"].height, content["Exhibit source"].top)

    def test_invalid_dates_or_unreadable_rows_cannot_be_silently_reordered_or_cut(self):
        events = self.layout["events"]
        for change in [{"when": "2026-02-30"}, {"when": "2025-12-03"}, {"event": "Long event " * 20}]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                entry = {**self.layout, "events": [events[0], {**events[1], **change}]}
                slides.validate(plan_for({"title": "Timeline", "layout": entry}))

class CaseStudy(unittest.TestCase):
    def setUp(self):
        self.layout = {"kind": "case", "source": "Log", "location": "Note to Table 1",
                       "situation": "The same group completed B faster. The two routes differed in length.",
                       "alternatives": [
                           {"explanation": "Route length", "test": "Compare routes of equal length."},
                           {"explanation": "Practice", "test": "Randomly assign an extra practice session."}]}
        self.plan = plan_for({"title": "What explains the gap?", "layout": self.layout, "notes": "Ask why."})

    def test_explanations_keep_their_tests_and_reader_visible_source_in_both_themes(self):
        for theme, text_color in [("classic", "202B38"), ("editorial", "FCFAF4")]:
            page = saved({**self.plan, "theme": theme}).slides[1]
            content = shapes(page)
            self.assertEqual(list(content), ["Title", "Situation", "Explanation 1", "Test 1", "Explanation 2",
                                             "Test 2", "Exhibit source"])
            self.assertEqual(content["Test 2"].text, self.layout["alternatives"][1]["test"])
            self.assertEqual(str(content["Test 1"].text_frame.paragraphs[0].font.color.rgb), text_color)
            self.assertEqual(content["Exhibit source"].text, "Pilot log, Note to Table 1")
            self.assertEqual(page.notes_slide.notes_text_frame.text, "Ask why.")

    def test_each_explanation_needs_its_own_discriminating_test(self):
        for edit in [{"explanation": "Practice"}, {"test": ""}, {"explanation": "X" * 30}]:
            with self.subTest(edit=edit), self.assertRaises(ValueError):
                plan = deepcopy(self.plan)
                plan["slides"][0]["layout"]["alternatives"][0].update(edit)
                slides.validate(plan)

class RouteStudy(unittest.TestCase):
    def test_all_three_modes_keep_identical_evidence_notes_and_attribution(self):
        from animate_powerpoint import inspect_file
        plan = json.loads((SKILL / "assets/research/route-study.json").read_text(encoding="utf-8"))
        observations = []
        for mode in ("none", "fade", "morph"):
            data, count = slides.render(slides.validate(plan), mode)
            self.assertEqual(count, 9)
            entries = inspect_file(data)["slides"]
            self.assertEqual([(s["slide"], s["transition_info"]["effect"]) for s in entries if s["has_transition"]],
                             [] if mode == "none" else [(3, mode)])
            deck = Presentation(data)
            observed = []
            for index in range(1, 8):
                page = deck.slides[index]
                self.assertIn("Exhibit source", shapes(page))
                self.assertIn(plan["slides"][index - 1]["notes"], page.notes_slide.notes_text_frame.text)
                observed.append(([shape.text for shape in page.shapes if shape.has_text_frame],
                                 page.notes_slide.notes_text_frame.text))
            a, b = shapes(deck.slides[4])["Exhibit"].chart.series[0].values
            self.assertEqual(b - a, float(shapes(deck.slides[1])["!!TimeGap"].text.replace("−", "-")))
            table = shapes(deck.slides[5])["Evidence comparison"].table
            groups = [int(shapes(deck.slides[3])[f"Stage {i}"].text) for i in (1, 2, 3)]
            for j in (1, 2):
                self.assertEqual(int(table.cell(1, j).text), groups[j - 1])
                self.assertEqual(int(table.cell(2, j).text), groups[2])
                self.assertEqual(float(table.cell(3, j).text.rstrip("%")), round(groups[2] * 100 / groups[j - 1], 1))
            observations.append(observed)
        self.assertEqual(observations[0], observations[1])
        self.assertEqual(observations[0], observations[2])

class SlideNavigation(unittest.TestCase):
    def test_every_slide_including_overflow_and_sources_has_a_real_title(self):
        entry = {"title": "Recruitment", "points": ["Public invitation"] * 30, "citations": ["Log"]}
        plan = plan_for(entry)
        plan["opening_notes"] = "Ask for an initial prediction."
        deck = saved(plan)
        self.assertGreater(len(deck.slides), 3)
        self.assertEqual(deck.slides[0].notes_slide.notes_text_frame.text, plan["opening_notes"])
        for slide in deck.slides:
            self.assertTrue(slide.shapes.title.is_placeholder)
            self.assertEqual(slide.shapes.title.name, "Title")
            self.assertEqual(slide.shapes[0].text, slide.shapes.title.text)

    def test_two_attribution_lines_fit_below_the_focus_explanation(self):
        plan = plan_for({"title": "How many?", "points": ["Look at the timed group."],
                         "focus": {"id": "Observed", "value": "24", "label": "People", "source": "Log",
                                   "location": "Table 1"}, "citations": ["Report"]})
        plan["sources"]["Report"] = {"short": "Field report", "reference": "Case discussion."}
        parts = shapes(saved(plan).slides[1])
        for first, second in [("Main points", "Exhibit source"), ("Exhibit source", "Citations")]:
            self.assertLessEqual(parts[first].top + parts[first].height, parts[second].top)
