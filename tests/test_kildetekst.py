"""Check physical source pages without inferring literary or scientific meaning."""

import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/academic-skill/scripts"
with patch.object(sys, "path", [str(SCRIPTS), *sys.path]):
    import kildetekst as sources


class LocalFiles(unittest.TestCase):
    def test_explicit_mapping_preserves_bom_text_lines_and_empty_pages(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "øving.MD"
            content = "Kapittel\r\nÆøå\f\fEtterord"
            path.write_bytes(content.encode("utf-8-sig"))
            pages = sources.load_sources([("A1", str(path))], {"A1"})
            self.assertEqual(pages, {"A1": ("Kapittel\nÆøå", "", "Etterord")})
            self.assertEqual(path.read_bytes(), content.encode("utf-8-sig"))

    def test_reject_conflicting_or_unknown_keys_before_reading(self):
        for key in ("A", "B", "", "../other"):
            with self.subTest(key=key), patch.object(sources, "read_pages") as reader:
                with self.assertRaises(ValueError):
                    sources.load_sources([("A", "one.txt"), (key, "two.txt")], {"A"})
                reader.assert_not_called()

    def test_no_implicit_conversion_of_unknown_or_binary_files(self):
        with TemporaryDirectory() as directory:
            for name, content in (("z.doc", b"test"), ("z.txt", b"a\x00"), ("z.txt", b"\xff\xfc")):
                path = Path(directory) / name
                path.write_bytes(content)
                with self.subTest(name=name), self.assertRaises(ValueError):
                    sources.read_pages(path)


class PdfSource(unittest.TestCase):
    def test_extract_real_pdf_without_shifting_blank_pages(self):
        from reportlab.pdfgen.canvas import Canvas

        with TemporaryDirectory() as directory:
            path = Path(directory) / "trial.pdf"
            pdf = Canvas(str(path), invariant=1)
            pdf.drawString(72, 720, "Appendix A")
            pdf.showPage()
            pdf.showPage()
            pdf.drawString(72, 720, "9 av 14 svarte på undersøkelsen.")
            pdf.save()
            raw = path.read_bytes()
            pages = sources.read_pages(path)
            self.assertEqual(len(pages), 3)
            self.assertFalse(pages[1].strip())
            self.assertIn("9 av 14 svarte på undersøkelsen.", pages[2])
            self.assertEqual(path.read_bytes(), raw)

    def test_no_bypass_for_protected_or_empty_files(self):
        from pypdf import PdfWriter

        with TemporaryDirectory() as directory:
            path = Path(directory) / "unreadable.pdf"
            writer = PdfWriter()
            writer.write(str(path))
            with self.assertRaisesRegex(ValueError, "no pages"):
                sources.read_pages(path)
            writer.add_blank_page(width=100, height=100)
            writer.encrypt("example")
            writer.write(str(path))
            with self.assertRaisesRegex(ValueError, "Encrypted"):
                sources.read_pages(path)

    def test_pdf_dependency_is_optional_and_has_a_text_fallback(self):
        with patch.dict(sys.modules, {"pypdf": None}), self.assertRaisesRegex(ValueError, "UTF-8 text export"):
            sources.read_pages(Path("paper.pdf"))


class PassageSearch(unittest.TestCase):
    def test_separate_literal_and_layout_matches(self):
        doc = sources.Document(("An exact finding.", "Effi\u00ad\nciency of ﬁsh\nin A\u030alesund."))
        self.assertEqual(doc.locate("An exact finding."), {
            "status": "exact", "pages": [1], "line": 1, "occurrences": 1, "unreadable_pages": [],
        })
        result = doc.locate("Efficiency  of fish in Ålesund.")
        self.assertEqual((result["status"], result["pages"]), ("normalized", [2]))
        self.assertNotIn("Ålesund", str(result))

    def test_no_silent_case_punctuation_or_sign_changes(self):
        doc = sources.Document(("Two-phase study: 19 av 14, 2.9 av 14, −9 av 14 and 9 av 14.5.",))
        for excerpt in ("two-phase", "Twophase", "phase study!", "9 av 14", "stu", "9 av 1"):
            with self.subTest(excerpt=excerpt):
                self.assertEqual(doc.locate(excerpt)["status"], "not_found")

    def test_ambiguity_empty_pages_and_fuzzy_matching_are_not_positive_hits(self):
        doc = sources.Document(("Same. Same. First", "Second. Same.", ""))
        self.assertEqual(doc.locate("Same."), {
            "status": "ambiguous", "pages": [1, 2], "occurrences": 3, "unreadable_pages": [3],
        })
        self.assertEqual(doc.locate("First Second.")["status"], "incomplete_text")
        self.assertEqual(doc.locate("First Second.")["pages"], [])
        self.assertEqual(sources.Document(("Same", "Sane")).locate("Some")["status"], "not_found")
        with self.assertRaises(ValueError):
            doc.locate(" \t")

    def test_physical_page_selects_a_repeat_and_reports_the_extracted_line(self):
        doc = sources.Document(("It happened.", "Notes.\n\nIt happened."))
        self.assertEqual(doc.locate("It happened.")["status"], "ambiguous")
        result = doc.locate("It happened.", 2)
        self.assertEqual((result["status"], result["pages"], result["line"]), ("exact", [2], 3))
        self.assertEqual(doc.locate("Notes.", 1)["other_pages"], [2])
        self.assertEqual(doc.locate("Notes.", 1)["status"], "wrong_page")

    def test_unavailable_page_is_distinct_from_an_absent_quote(self):
        doc = sources.Document(("See below.", "", "Example."))
        self.assertEqual(doc.locate("Example.", 2)["status"], "incomplete_text")
        self.assertEqual(doc.locate("Example.", 2)["other_pages"], [3])
        self.assertEqual(doc.locate("Example.", 4)["status"], "out_of_range")
        self.assertEqual(doc.locate("Missing.", 1)["status"], "not_found")
        for page in (0, False, "1", 1.5):
            with self.subTest(page=page), self.assertRaises(ValueError):
                doc.locate("Example.", page)

    def test_overlapping_occurrences_also_require_review(self):
        result = sources.Document(("Very very very very different",)).locate("very very")
        self.assertEqual((result["status"], result["occurrences"]), ("ambiguous", 2))

    def test_damaged_text_on_a_matching_page_is_not_silently_accepted(self):
        doc = sources.Document(("9 av 14 \ufffd.", "Clean text."))
        result = doc.locate("9 av 14", 1)
        self.assertEqual((result["status"], result["pages"]), ("incomplete_text", [1]))
        self.assertEqual(doc.locate("Clean text.", 2)["status"], "exact")

    def test_direct_quotes_are_contiguous_and_cannot_be_assembled_across_sources(self):
        passages = ["We found no", "significant effect."]
        claim = 'They wrote “no significant effect” and «We found no».'
        self.assertEqual(sources.direct_quotes(claim, passages), {"checked": 2, "unmatched": [1]})
        self.assertEqual(sources.direct_quotes('"We […] effect."', passages)["unmatched"], [1])
        self.assertEqual(sources.direct_quotes('”We found no”', passages)["unmatched"], [])

    def test_linguistic_cues_prompt_a_review_without_claiming_a_verdict(self):
        cues = sources.wording_cues
        self.assertEqual(cues("Alle 14 svarte.", ["9 av 14 svarte."]), ["universal"])
        self.assertEqual(cues("It worked.", ["It didn't work."]), ["negation"])
        self.assertEqual(cues("Det verka ikkje.", ["It did not work."]), [])
        self.assertEqual(cues("X caused Y.", ["X was associated with Y."]), ["causal"])
        self.assertEqual(cues("Det beviser at X førte til Y.", ["Mulig sammenheng."]), ["causal", "certainty"])
        self.assertEqual(cues("A changed.", ["No difference in B.", "A changed."]), [])

    def test_single_quoted_english_passages_preserve_internal_apostrophes(self):
        passages = ["It wasn’t clear.", "They didn't respond."]
        report = sources.direct_quotes("She wrote ‘It wasn’t clear’ and 'They didn't respond'.", passages)
        self.assertEqual(report, {"checked": 2, "unmatched": []})
        altered = sources.direct_quotes("They wrote ‘It was clear’ and 'They did respond'.", passages)
        self.assertEqual(altered, {"checked": 2, "unmatched": [1, 2]})
        prose = "It wasn't the author's claim. They didn’t measure the participants’ grades."
        self.assertEqual(sources.direct_quotes(prose, passages), {"checked": 0, "unmatched": []})

    def test_no_fragments_of_spaced_or_decimal_values(self):
        for source, excerpt in [("− 9 av 14", "9 av 14"), ("1\u202f200 kroner", "200 kroner"),
                                ("1 000", "1"), ("p < .05", "05")]:
            with self.subTest(source=source):
                self.assertEqual(sources.Document((source,)).locate(excerpt)["status"], "not_found")
        self.assertEqual(sources.Document(("1 000 kroner",)).locate("1 000 kroner")["status"], "exact")

    def test_corrupted_text_layer_cannot_clear_an_otherwise_matching_quote(self):
        for signal, code in (("\u0000", "unmapped_characters"), ("\ue001", "unmapped_characters"),
                             ("(cid:23)", "missing_glyph_map"), ("\ufffd", "replacement_character")):
            page = "Value: 15 " + signal
            with self.subTest(code=code):
                self.assertIn(code, sources.text_layer_warnings(page))
                doc = sources.Document((page, "Value: 16"))
                self.assertEqual(doc.locate("Value: 15", 1)["status"], "incomplete_text")
                self.assertEqual(doc.locate("Value: 16", 2)["status"], "exact")
        self.assertEqual(sources.text_layer_warnings("\u200b\u200e"), ["invisible_text"])
        self.assertEqual(sources.text_layer_warnings("\n "), ["no_text"])

    def test_short_non_latin_and_bidirectional_pages_are_not_inherently_corrupt(self):
        for page in ("表", "١٢", "−1,4", "ឧទាហរណ៍", "\u200eتجربة", "Nå\n\t7"):
            with self.subTest(page=page):
                self.assertFalse(sources.text_layer_warnings(page))
