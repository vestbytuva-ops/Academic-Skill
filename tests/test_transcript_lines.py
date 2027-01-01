"""Line ranges bind quotes to the cited passage on a known physical page."""

from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

SKILL = Path(__file__).resolve().parents[1] / "skills/academic-skill"
with patch.object(sys, "path", [str(SKILL / "scripts"), *sys.path]):
    import sjekk_forskningslogg as ledger


class TranscriptLines(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "interview.txt"
        self.path.write_text("Interview opening\nI read on.\nI looked it up.\f"
                             "Another interview\nI read on.\nI asked for help.\n", encoding="utf-8")
        self.data = {
            "question": "What did participants do?",
            "sources": [{"id": "P1", "title": "Interview", "locator": "page 1",
                         "access": "excerpt"}],
            "claims": [{"id": "claim", "text": "They read on.",
                        "evidence": [{"source": "P1", "assessment": "supports", "location": "page 1, line 2",
                                      "page": 1, "lines": [2, 2], "quote": "I read on."}]}],
        }
        self.evidence = self.data["claims"][0]["evidence"][0]

    def report(self):
        return ledger.report(self.data, bindings=[("P1", self.path)])

    def test_exact_line_and_wrong_range(self):
        report = self.report()
        self.assertEqual(report["matches"][0]["status"], "exact")
        self.assertEqual(report["review"], [])
        self.evidence["lines"] = [3, 3]
        report = self.report()
        self.assertEqual(report["matches"][0]["status"], "wrong_lines")
        self.assertIn("wrong_lines", report["review"][0])
        self.assertEqual(report["quantities"], [])
        self.evidence["page"] = 2
        self.evidence["lines"] = [2, 2]
        self.assertEqual(self.report()["matches"][0]["status"], "exact")

    def test_cross_line_quote_and_out_of_range(self):
        self.evidence["quote"] = "I read on.\nI looked it up."
        self.evidence["lines"] = [2, 3]
        self.assertEqual(self.report()["matches"][0]["status"], "exact")
        self.evidence["lines"] = [2, 4]
        with self.assertRaisesRegex(ValueError, "beyond"):
            self.report()

    def test_ambiguous_match_and_invalid_line_ranges(self):
        self.path.write_text("I read on. I read on.\nOne more line", encoding="utf-8")
        self.evidence["lines"] = [1, 1]
        self.assertEqual(self.report()["matches"][0]["status"], "ambiguous")
        for lines in (None, [0, 1], [2, 1], [True, 1], [1], "1-2"):
            with self.subTest(lines=lines), self.assertRaisesRegex(ValueError, "lines"):
                self.evidence["lines"] = lines
                self.report()
        self.evidence["lines"] = [1, 1]
        del self.evidence["quote"]
        with self.assertRaisesRegex(ValueError, "page"):
            self.report()
        self.evidence["quote"] = "I read on."
        del self.evidence["page"]
        with self.assertRaisesRegex(ValueError, "lines"):
            self.report()

    def test_range_disambiguates_repeated_words_and_preserves_page_line(self):
        self.path.write_text("I read on.\n\nI read on.\nOther", encoding="utf-8")
        self.evidence["lines"] = [2, 3]
        match = self.report()["matches"][0]
        self.assertEqual((match["status"], match["line"]), ("exact", 3))
        self.evidence["lines"] = [4, 4]
        self.assertEqual(self.report()["matches"][0]["status"], "wrong_lines")

    def test_requires_bound_text_source(self):
        self.assertRaisesRegex(ValueError, "lines", ledger.report, self.data)
