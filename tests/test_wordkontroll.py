"""Run the submission reader on temporary Word documents and minimal XML fixtures."""

import json
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile

from docx import Document

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/academic-skill/scripts"
with patch.object(sys, "path", [str(SCRIPTS), *sys.path]):
    import wordkontroll as word
    from innleveringsfil import Block, read_manuscript
    from sjekk_innlevering import audit


class WordChecks(unittest.TestCase):
    def setUp(self):
        area = TemporaryDirectory()
        self.addCleanup(area.cleanup)
        self.path = Path(area.name) / "course.DOCX"

    def write(self, body, **parts):
        ns = word.W[1:-1]
        with ZipFile(self.path, "w") as package:
            package.writestr("word/document.xml",
                             f'<w:document xmlns:w="{ns}"><w:body>{body}</w:body></w:document>')
            for name, content in parts.items():
                package.writestr(name, content)

    def test_real_word_file_preserves_empty_paragraph_numbers_and_run_boundaries(self):
        doc = Document()
        doc.add_heading("Drøfting", level=2)
        doc.add_paragraph()
        p = doc.add_paragraph("Kil")
        p.add_run("dene").bold = True
        p.add_run("\ter ulike.")
        doc.add_table(rows=1, cols=1).cell(0, 0).text = "Table value"
        doc.save(self.path)
        original = self.path.read_bytes()
        read = read_manuscript(self.path)
        self.assertEqual(read.blocks, (Block("P1", "Drøfting", 2), Block("P3", "Kildene er ulike."),
                                       Block("P4", "Table value", table=True)))
        result = audit(read, {"sections": [{"id": "D", "titles": ["Drøfting"]}],
                              "words": {"include_tables": False}}, complete=True)
        self.assertEqual(result["sections"]["D"]["status"], "located")
        self.assertEqual(result["words"]["count"], 4)
        self.assertEqual(self.path.read_bytes(), original)

    def test_override_heading_levels_and_keep_hyperlink_text_only(self):
        self.write('<w:p><w:pPr><w:outlineLvl w:val="2"/></w:pPr>'
                   '<w:hyperlink w:anchor="secret"><w:r><w:t>Result</w:t></w:r></w:hyperlink></w:p>')
        self.assertEqual(read_manuscript(self.path).blocks, (Block("P1", "Result", 3),))

    def test_invalid_or_oversized_input_never_generates_a_clean_report(self):
        self.path.write_bytes(b"not Open XML")
        with self.assertRaises(ValueError):
            read_manuscript(self.path)
        for raw in ("", "<w:p>", "<!DOCTYPE t>"):
            self.write(raw)
            with self.assertRaises(ValueError):
                read_manuscript(self.path)
        self.write("<w:p><w:r><w:t>Text</w:t></w:r></w:p>")
        with patch.object(word, "MAX_XML", 10), self.assertRaisesRegex(ValueError, "exceeds"):
            read_manuscript(self.path)

    def test_review_signals_count_the_current_view_and_omit_hidden_or_removed_content(self):
        self.write('<w:p><w:r><w:t>New </w:t></w:r>'
                   '<w:ins w:author="Sensitive"><w:r><w:t>text</w:t></w:r></w:ins>'
                   '<w:del><w:r><w:delText>deleted</w:delText></w:r></w:del>'
                   '<w:r><w:rPr><w:vanish/></w:rPr><w:t>hidden</w:t></w:r>'
                   '<w:fldSimple w:dirty="true"><w:r><w:t> here</w:t></w:r></w:fldSimple></w:p>',
                   **{"word/comments.xml": "<private>comment</private>"})
        doc = read_manuscript(self.path)
        self.assertEqual(doc.blocks, (Block("P1", "New text here"),))
        report = audit(doc)
        self.assertEqual([r["code"] for r in report["review"]],
                         ["word_comments", "word_revisions", "word_hidden", "word_stale_field"])
        self.assertNotIn("Sensitive", str(report))

    def test_out_of_body_content_limits_completeness_even_with_visible_text(self):
        self.write('<w:p><w:r><w:rPr><w:vanish w:val="off"/></w:rPr><w:t>Main</w:t>'
                   '<w:footnoteReference w:id="4"/></w:r></w:p>')
        report = audit(read_manuscript(self.path), complete=True)
        self.assertEqual(report["scope"], "partial")
        self.assertEqual(report["review"], [{"code": "word_outside_body"}])

    def test_actual_comment_is_detected_without_extracting_text_or_signatures(self):
        doc = Document()
        run = doc.add_paragraph().add_run("Paragraph")
        doc.add_comment(run, text="Pending change", author="Example Writer", initials="EW")
        doc.save(self.path)
        report = audit(read_manuscript(self.path))
        self.assertEqual(report["review"], [{"code": "word_comments"}])
        self.assertNotIn("Example Writer", str(report))
        self.assertNotIn("Pending change", str(report))

    def test_anonymous_check_is_opt_in_and_withholds_metadata_and_personal_values(self):
        doc = Document()
        doc.core_properties.author = "Fictional Writer"
        doc.core_properties.last_modified_by = "Fictional Editor"
        doc.add_paragraph("Studentnummer: 12345678")
        doc.add_paragraph("writer@example.org")
        self.path = self.path.with_name("0000-0000-0000-000X.docx")
        doc.save(self.path)
        before = self.path.read_bytes()
        cmd = [sys.executable, "-S", str(SCRIPTS / "sjekk_innlevering.py"), str(self.path)]
        basic = json.loads(subprocess.check_output(cmd))
        self.assertNotIn("anonymity", basic)
        self.assertFalse(basic["review"])
        result = subprocess.run(cmd + ["--anonymous"], capture_output=True, encoding="utf-8")
        self.assertEqual(result.returncode, 1, result.stderr)
        report = json.loads(result.stdout)
        self.assertTrue(report["anonymity"]["manual_review_needed"])
        self.assertEqual([item["code"] for item in report["review"]],
                         ["possible_email", "possible_orcid", "possible_student_id", "word_author", "word_editor"])
        self.assertEqual(report["review"][1]["locations"], ["filename"])
        for value in ("Fictional", "12345678", "@example", "0000-0000"):
            self.assertNotIn(value, result.stdout)
        self.assertEqual(self.path.read_bytes(), before)

    def test_anonymous_review_includes_running_text_without_adding_it_to_the_word_count(self):
        doc = Document()
        doc.core_properties.author = ""
        doc.add_paragraph("Two words")
        header = doc.sections[0].header.paragraphs[0]
        header.add_run("writer@")
        header.add_run("example.org").italic = True
        doc.sections[0].footer.add_paragraph("Student ID: 1234567")
        doc.save(self.path)
        original = self.path.read_bytes()
        cmd = [sys.executable, "-S", str(SCRIPTS / "sjekk_innlevering.py"), str(self.path), "--complete"]
        plain = json.loads(subprocess.check_output(cmd))
        self.assertEqual(plain["review"], [])
        self.assertEqual(plain["words"]["count"], 2)
        self.assertFalse(read_manuscript(self.path).identity_markers)
        result = subprocess.run([*cmd, "--anonymous"], capture_output=True)
        self.assertEqual(result.returncode, 1, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["words"], plain["words"])
        self.assertIn("word_headers_footers_notes", report["anonymity"]["checked"])
        self.assertEqual(report["review"], [
            {"code": "possible_email", "locations": ["header1-P1"]},
            {"code": "possible_student_id", "locations": ["footer1-P2"]},
        ])
        for value in (b"writer", b"example.org", b"1234567"):
            self.assertNotIn(value, result.stdout)
        self.assertEqual(self.path.read_bytes(), original)

    def test_note_locations_are_independent_of_body_paragraphs_and_comments_stay_private(self):
        paragraph = "<w:p><w:r><w:t>0000-0001-0002-000X</w:t></w:r></w:p>"
        note = f'<w:footnotes xmlns:w="{word.W[1:-1]}"><w:footnote>{paragraph}</w:footnote></w:footnotes>'
        self.write("<w:p><w:r><w:t>One</w:t></w:r></w:p>",
                   **{"word/footnotes.xml": note, "word/endnotes.xml": note.replace("footnote", "endnote"),
                      "word/comments.xml": "<private>unparsed", "word/header-private.xml": "<ignored>"})
        doc = read_manuscript(self.path, anonymous=True)
        self.assertEqual(doc.blocks, (Block("P1", "One"),))
        self.assertEqual(doc.notes, ("word_comments",))
        self.assertEqual(doc.identity_markers, (("orcid", "endnotes-P1"), ("orcid", "footnotes-P1")))
        self.assertNotIn("0000-0001", repr(doc))
        with patch.object(word, "MAX_XML", len(note.encode()) + 5), self.assertRaisesRegex(ValueError, "notes exceed"):
            read_manuscript(self.path, anonymous=True)

    def test_unreadable_header_prevents_anonymous_clearance_only_when_requested(self):
        self.write("<w:p><w:r><w:t>Body</w:t></w:r></w:p>", **{"word/header1.xml": "<unclosed>"})
        self.assertEqual(read_manuscript(self.path).blocks, (Block("P1", "Body"),))
        with self.assertRaisesRegex(ValueError, "Could not read DOCX"):
            read_manuscript(self.path, anonymous=True)
