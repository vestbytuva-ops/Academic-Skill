"""Verify that a local assignment plan never silently grades a missing section."""

import sys
import unittest
from pathlib import Path
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/academic-skill/scripts"
with patch.object(sys, "path", [str(SCRIPTS), *sys.path]):
    from innleveringsfil import Block, Manuscript, markdown
    from sjekk_innlevering import audit


def md(text):
    blocks, gaps = markdown(text.splitlines())
    return Manuscript("md", tuple(blocks), tuple(gaps))


class Sections(unittest.TestCase):
    def setUp(self):
        self.plan = {"sections": [{"id": "D", "titles": ["Drøfting", "Discussion"]}]}

    def test_heading_match_is_localized_and_does_not_assess_quality(self):
        doc = md("# 2.1 DRØFTING\n## Example\nBody.\n# End")
        result = audit(doc, self.plan)
        self.assertEqual(result["sections"]["D"], {"status": "located", "locations": ["L1"]})
        self.assertEqual(result["review"], [])
        self.assertNotIn("Body.", str(result))

    def test_empty_missing_and_ambiguous_are_different(self):
        for body, state in [("# Discussion\n# Notes\nSome text.", "empty"),
                            ("# Discussion prompts\nBody.", "missing"),
                            ("# Discussion\nA\n# Drøfting\nB", "ambiguous")]:
            with self.subTest(body=body):
                result = audit(md(body), self.plan, complete=True)
                self.assertEqual(result["review"][0]["code"], "section_" + state)
                self.assertEqual(result["sections"]["D"]["status"], state)

    def test_absence_requires_full_coverage_and_a_supported_heading_format(self):
        for doc, complete in ((md("Text"), False), (md("# Discussion"), False),
                              (md("Text\n~~~"), True), (Manuscript("txt", (Block("L1", "Text"),)), True)):
            self.assertEqual(audit(doc, self.plan, complete=complete)["sections"]["D"]["status"], "unknown")

    def test_unknown_fields_empty_titles_and_duplicate_ids_are_errors(self):
        row = self.plan["sections"][0]
        for plan in ({}, {"sectons": []}, {"sections": [row, row]}, {"sections": [dict(row, titles=[])]},
                     {"sections": [dict(row, titles=[1])]}, {"sections": [dict(row, level=3)]}):
            with self.subTest(plan=plan), self.assertRaises(ValueError):
                audit(md("Text"), plan)


class WordLimits(unittest.TestCase):
    def setUp(self):
        self.doc = md("# Title\nAn A‑level study didn't cost 12,5.\n\nItem | Count\n---|---\nA | 4")

    def test_expose_scope_and_split_headings_tables_and_body(self):
        self.assertEqual(audit(self.doc)["words"], {
            "count": 11, "parts": {"body": 6, "headings": 1, "tables": 4}, "status": "measured",
        })
        rule = {"min": 6, "max": 6, "include_tables": False, "include_headings": False}
        report = audit(self.doc, {"words": rule}, complete=True)
        self.assertEqual(report["words"]["count"], 6)
        self.assertEqual(report["words"]["status"], "within")
        self.assertEqual(report["review"], [])

    def test_report_the_difference_only_when_the_requested_scope_is_available(self):
        for rule, code in (({"min": 13}, "below"), ({"max": 9}, "above")):
            report = audit(self.doc, {"words": rule}, complete=True)
            self.assertEqual(report["review"], [{"code": "words_" + code, "difference": 2}])
            self.assertEqual(audit(self.doc, {"words": rule})["review"], [{"code": "words_unknown"}])

    def test_invalid_or_conflicting_bounds_do_not_become_advice(self):
        for rule in ({"max": True}, {"max": 1.0}, {"min": -1}, {"max": None},
                     {"min": 8, "max": 5}, {"include_tables": 0}, {"include_headings": "yes"}):
            with self.subTest(rule=rule), self.assertRaises(ValueError):
                audit(self.doc, {"words": rule}, complete=True)

    def test_nested_exclusions_end_at_the_next_peer_and_are_counted_once(self):
        doc = md("# Start\nKeep\n# References\nSkip two\n## Sources\nHidden\n# End\nCount")
        rule = {"exclude_sections": ["References", "sources"], "max": 4}
        words = audit(doc, {"words": rule}, complete=True)["words"]
        self.assertEqual((words["count"], words["excluded_section_words"], words["status"]), (4, 5, "within"))

    def test_ambiguous_and_missing_exclusions_never_pass_a_limit(self):
        doc = md("# Annex\nSome\n# Annex\nMore")
        rule = {"exclude_sections": ["Annex", "Notes"], "max": 100}
        result = audit(doc, {"words": rule}, complete=True)
        self.assertEqual([r["code"] for r in result["review"]],
                         ["exclusion_ambiguous", "exclusion_unlocated", "words_unknown"])
        self.assertEqual(result["review"][0]["locations"], ["L1", "L3"])
        self.assertEqual(result["words"]["count"], 4)
        self.assertEqual(result["words"]["status"], "unknown")


class Assessment(unittest.TestCase):
    def setUp(self):
        self.doc = md("# Result\nOne comparison.\nAnother point.")
        self.row = {"id": "A", "requirement": "Compare the accounts."}

    def test_recorded_and_supported_scope_are_separate(self):
        plan = {"criteria": [dict(self.row, status="met", location="L2"),
                             dict(self.row, id="B", status="partial", location="L3", action="Add evidence"),
                             dict(self.row, id="C", status="missing", reason="Appendix absent"),
                             dict(self.row, id="D", status="not_applicable", reason="No experiment"),
                             dict(self.row, id="E")]}
        out = audit(self.doc, plan)
        self.assertEqual(out["criteria"]["A"], {"recorded": "met", "location": "L2", "status": "met"})
        self.assertEqual(out["criteria"]["C"], {"recorded": "missing", "status": "unknown"})
        self.assertEqual([(r["check"], r["action_recorded"]) for r in out["review"]],
                         [("B", True), ("C", False), ("E", False)])
        self.assertEqual(audit(self.doc, plan, complete=True)["criteria"]["C"]["status"], "missing")
        for private in ("Appendix absent", "Add evidence", "Compare the accounts", "One comparison"):
            self.assertNotIn(private, str(out))

    def test_unknown_location_and_incomplete_justification(self):
        plan = {"criteria": [dict(self.row, status="met", location="L88")]}
        result = audit(self.doc, plan, complete=True)
        self.assertEqual(result["criteria"]["A"]["status"], "unknown")
        for status in ("met", "partial", "missing", "not_applicable", "pass"):
            with self.subTest(status=status), self.assertRaises(ValueError):
                audit(self.doc, {"criteria": [dict(self.row, status=status)]})
        for invalid in ({"criteria": []}, {"sections": []}, {"words": {}}):
            with self.assertRaises(ValueError):
                audit(self.doc, invalid)

    def test_stale_assessments_are_not_silently_reused_after_revision(self):
        row = dict(self.row, status="met", location="L2", quote="One comparison.")
        plan = {"criteria": [row]}
        result = audit(self.doc, plan)
        self.assertEqual(result["criteria"]["A"]["quote"], "exact")
        self.assertEqual(result["review"], [])
        for body, expected, locations in (("Added\n# Result\nOne comparison.", "moved", ["L3"]),
                                           ("A\nOne   comparison.", "normalized", ["L2"]),
                                           ("A\nOne comparison. One comparison.", "ambiguous", ["L2"]),
                                           ("A\nAnother point.", "not_found", []),
                                           ("One comparison.", "moved", ["L1"])):
            with self.subTest(body=body):
                result = audit(md(body), plan, complete=True)
                self.assertEqual(result["criteria"]["A"]["quote"], expected)
                self.assertEqual(result["criteria"]["A"]["status"], "unknown")
                issue = next(item for item in result["review"] if item["code"] == "recheck_quote")
                self.assertEqual(issue["locations"], locations)
                self.assertNotIn("One comparison", str(result))


class DraftMarkers(unittest.TestCase):
    def test_markers_are_grouped_without_reproducing_surrounding_text(self):
        draft = md("# Results\nTODO private FIXME\nSource [citation needed]\n"
                   "Error! Reference source not found.\nTBD\n[kilde mangler]")
        self.assertEqual(audit(draft)["review"], [
            {"code": "draft_marker", "locations": ["L2", "L5"]},
            {"code": "missing_citation", "locations": ["L3", "L6"]},
            {"code": "broken_field", "locations": ["L4"]},
        ])
        self.assertNotIn("private", str(audit(draft)))

    def test_no_marker_for_ordinary_words_or_fenced_samples(self):
        draft = md("She keeps a todo list. STK\n~~~\nTODO\n[?]\n~~~\n[Source](https://example.org/TBD)")
        self.assertEqual(audit(draft)["review"], [])
        norsk = md("Feil! Fant ikke referansekilden.\n[kjelde manglar]")
        self.assertEqual([row["code"] for row in audit(norsk)["review"]], ["broken_field", "missing_citation"])


class NumberedItems(unittest.TestCase):
    def test_exclude_bibliography_labels_independently_and_resume_in_the_appendix(self):
        doc = md("See table 1.\n# Works cited\nReport, table 2.\n# Appendix\nTable 1: Results")
        plan = {"cross_references": {"exclude_sections": ["Works cited"]}}
        result = audit(doc, plan)
        self.assertEqual(result["review"], [])
        self.assertEqual(list(result["cross_references"]), ["table 1"])
        self.assertEqual(result["words"], audit(doc)["words"])
        only_words = {"words": {"exclude_sections": ["Works cited"]}}
        self.assertIn("table 2", audit(doc, only_words, check_labels=True)["cross_references"])
        with self.assertRaises(ValueError):
            audit(doc, {"cross_references": {"exclude": ["Works cited"]}})

    def test_captions_and_references_across_languages(self):
        draft = md("Figure 1 shows this. See Fig. 1 and table 2.1.\n**Figur 1:** Reading\nTabell 2.1 – Count")
        self.assertNotIn("cross_references", audit(draft))
        result = audit(draft, check_labels=True)
        self.assertEqual(result["review"], [])
        self.assertEqual(result["cross_references"], {
            "figure 1": {"captions": ["L2"], "mentions": ["L1"]},
            "table 2.1": {"captions": ["L3"], "mentions": ["L1"]},
        })

    def test_duplicate_label_and_unseen_targets_keep_separate_locations(self):
        draft = md("Se figur 2 og tabell 1.\nTabell 1. Antall\nTable 1: Changes\nFigur 1: Unntak")
        issues = audit(draft, check_labels=True)["review"]
        self.assertEqual(issues, [
            {"code": "caption_unseen", "check": "figure 2", "locations": ["L1"]},
            {"code": "duplicate_caption", "check": "table 1", "locations": ["L2", "L3"]},
            {"code": "mention_unseen", "check": "figure 1", "locations": ["L4"]},
        ])
        self.assertFalse(audit(md("Figure 1a. See table 2b."), check_labels=True)["cross_references"])
