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

    def test_wrapped_number_cannot_borrow_a_match_elsewhere_on_page(self):
        self.path.write_text("Last year they recruited 500 people.\nThey recruited 2\n500 people this year.",
                             encoding="utf-8")
        self.evidence.update(quote="500 people", lines=[3, 3])
        result = self.report()
        self.assertEqual(result["matches"][0]["status"], "wrong_lines")
        self.assertEqual(result["matches"][0]["line"], 1)
        self.assertEqual(result["quantities"], [])
        self.evidence.update(quote="2 500 people", lines=[2, 3])
        self.assertEqual(self.report()["matches"][0]["status"], "normalized")

    def test_actual_normalized_match_controls_literal_status(self):
        self.path.write_text("They recruited 2\n500 people.\nThey recruited 500  people.", encoding="utf-8")
        self.evidence.update(quote="500 people", lines=[1, 3])
        match = self.report()["matches"][0]
        self.assertEqual(match["status"], "normalized")
        self.assertNotIn("line", match)

    def test_wrap_at_end_and_soft_hyphen_join(self):
        self.path.write_text("2 participants\n2\n500 participants\nA re\u00ad\nport", encoding="utf-8")
        self.evidence.update(quote="2", lines=[2, 2])
        self.assertEqual(self.report()["matches"][0]["status"], "wrong_lines")
        self.evidence.update(quote="report", lines=[4, 5])
        self.assertEqual(self.report()["matches"][0]["status"], "normalized")
        self.evidence["lines"] = [4, 4]
        self.assertEqual(self.report()["matches"][0]["status"], "wrong_lines")

    def test_layout_spacing_does_not_split_grouped_or_signed_amounts(self):
        for suffix in (".txt", ".md"):
            self.path = self.path.with_suffix(suffix)
            for prefix, amount in (("The total was 1", "500 kroner."), ("The total was −", "50 kroner.")):
                with self.subTest(suffix=suffix, prefix=prefix):
                    self.path.write_text(prefix + "\n\n" + amount, encoding="utf-8")
                    self.evidence.update(quote=amount, lines=[3, 3])
                    self.assertEqual(self.report()["matches"][0]["status"], "not_found")
                    if prefix.endswith("1"):
                        self.evidence.update(quote=prefix, lines=[1, 1])
                        self.assertEqual(self.report()["matches"][0]["status"], "not_found")
                    self.evidence.update(quote=prefix + " " + amount, lines=[1, 3])
                    self.assertEqual(self.report()["matches"][0]["status"], "normalized")

    def test_wrapped_amount_with_label_like_text_is_protected_by_default(self):
        for suffix in (".txt", ".md"):
            self.path = self.path.with_suffix(suffix)
            self.path.write_text("The study paid each\nparticipant 2\n500 kroner.", encoding="utf-8")
            self.evidence.update(quote="500 kroner.", lines=[3, 3])
            self.assertEqual(self.report()["matches"][0]["status"], "not_found")
            self.evidence.update(quote="2 500 kroner.", lines=[2, 3])
            self.assertEqual(self.report()["matches"][0]["status"], "normalized")
            self.path.write_text("Participant 2\n\n500 people attended.", encoding="utf-8")
            self.evidence.update(quote="500 people attended.", lines=[3, 3])
            self.assertEqual(self.report()["matches"][0]["status"], "not_found")
            self.data["sources"][0]["numbered_speaker_labels"] = True
            self.assertEqual(self.report()["matches"][0]["status"], "exact")
            del self.data["sources"][0]["numbered_speaker_labels"]

    def test_label_format_requires_boolean(self):
        self.data["sources"][0]["numbered_speaker_labels"] = "false"
        with self.assertRaisesRegex(ValueError, "numbered_speaker_labels"):
            self.report()

    def test_soft_wrap_in_markdown_heading_keeps_physical_lines(self):
        self.path = self.path.with_suffix(".md")
        self.path.write_text("## Semi\u00ad\nstructured interview\nI read on.", encoding="utf-8")
        self.evidence.update(lines=[3, 3])
        match = self.report()["matches"][0]
        self.assertEqual(match["status"], "exact")
        self.assertEqual(match["line"], 3)
        self.evidence.update(quote="Semistructured interview", lines=[1, 2])
        self.assertEqual(self.report()["matches"][0]["status"], "normalized")

    def test_standalone_numbered_speaker_starts_a_turn(self):
        self.data["sources"][0]["numbered_speaker_labels"] = True
        for label in ("Participant 2", "Speaker 12", "Interviewer 3", "P2"):
            with self.subTest(label=label):
                self.path.write_text(label + "\n\n500 people attended.", encoding="utf-8")
                self.evidence.update(quote="500 people attended.", lines=[3, 3])
                match = self.report()["matches"][0]
                self.assertEqual(match["status"], "exact")
                self.assertEqual(match["line"], 3)
        self.path.write_text("The total for participant 2\n\n500 people attended.", encoding="utf-8")
        self.assertEqual(self.report()["matches"][0]["status"], "not_found")

    def test_numbered_heading_is_separate_from_markdown_paragraph(self):
        self.path = self.path.with_suffix(".md")
        self.path.write_text("500 people attended.\n\n## Participant 2\n  \n500 people attended.", encoding="utf-8")
        self.evidence.update(quote="500 people attended.", lines=[5, 5])
        match = self.report()["matches"][0]
        self.assertEqual((match["status"], match["line"]), ("exact", 5))
        self.evidence.update(quote="Participant 2", lines=[3, 3])
        self.assertEqual(self.report()["matches"][0]["status"], "exact")
        self.evidence.update(quote="Participant 2 500 people", lines=[3, 5])
        self.assertEqual(self.report()["matches"][0]["status"], "normalized")

    def test_requires_bound_text_source(self):
        self.assertRaisesRegex(ValueError, "lines", ledger.report, self.data)
