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
