"""Exercise the submission readers and their coverage contract."""

import json
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/academic-skill/scripts"
with patch.object(sys, "path", [str(SCRIPTS), *sys.path]):
    import innleveringsfil as files
    import sjekk_innlevering as submission


class TextInput(unittest.TestCase):
    def setUp(self):
        area = TemporaryDirectory()
        self.addCleanup(area.cleanup)
        self.path = Path(area.name) / "Øving.TXT"

    def test_unicode_bom_line_numbers_and_read_only_scope(self):
        self.path.write_bytes("\nFørste linje.\r\n\r\n Siste del.".encode("utf-8-sig"))
        before = self.path.read_bytes()
        doc = files.read_manuscript(self.path)
        self.assertEqual(doc.blocks, (files.Block("L2", "Første linje."), files.Block("L4", "Siste del.")))
        self.assertEqual(submission.audit(doc)["scope"], "partial")
        self.assertEqual(submission.audit(doc, complete=True)["scope"], "complete")
        self.assertEqual(self.path.read_bytes(), before)

    def test_no_guessing_for_empty_binary_or_unknown_input(self):
        for raw in (b"", b"  \n ", b"abc\x00", b"\xff"):
            self.path.write_bytes(raw)
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                files.read_manuscript(self.path)
        with self.assertRaises(ValueError):
            files.read_manuscript(self.path.with_suffix(".doc"))

    def test_damaged_input_limits_coverage_and_report_omits_the_manuscript(self):
        self.path.write_text("Sensitive text.\nLost \ufffd", encoding="utf-8")
        result = subprocess.run([sys.executable, "-S", str(SCRIPTS / "sjekk_innlevering.py"),
                                 str(self.path), "--complete"], capture_output=True, encoding="utf-8")
        self.assertEqual(result.returncode, 1, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual((data["scope"], data["gaps"]), ("partial", ["L2"]))
        self.assertNotIn("Sensitive", result.stdout)
        self.assertNotIn(self.path.name, result.stdout)

    def test_markdown_preserves_heading_depth_and_omits_destinations_and_code(self):
        path = self.path.with_suffix(".md")
        path.write_text("---\nauthor: Test\n---\nTitle\n===\n## Evidence ##\n"
                        "See [the study](https://example.org).\n~~~~txt\n# Hidden\n~~~\n~~~~\n"
                        "Item | Count\n---|---\nA | 4\n\nLast.", encoding="utf-8")
        doc = files.read_manuscript(path)
        self.assertEqual(doc.blocks, (
            files.Block("L4", "Title", 1), files.Block("L6", "Evidence", 2),
            files.Block("L7", "See the study."), files.Block("L12", "Item | Count", table=True),
            files.Block("L14", "A | 4", table=True), files.Block("L16", "Last."),
        ))
        self.assertEqual(doc.gaps, ())

    def test_unterminated_example_marks_the_start_of_the_gap(self):
        path = self.path.with_suffix(".md")
        path.write_text("Text\n~~~py\nhidden\n# Never visible", encoding="utf-8")
        result = files.read_manuscript(path)
        self.assertEqual(result.gaps, ("L2",))
        self.assertEqual(len(result.blocks), 1)

    def test_pdf_reuses_physical_page_numbers_and_flags_author_only_on_request(self):
        from reportlab.pdfgen.canvas import Canvas

        path = self.path.with_suffix(".pdf")
        pdf = Canvas(str(path), invariant=1)
        pdf.setAuthor("Private author")
        pdf.showPage()
        pdf.drawString(50, 700, "TODO revision")
        pdf.save()
        before = path.read_bytes()
        doc = files.read_manuscript(path)
        self.assertEqual(doc.identity, ())
        self.assertEqual(doc.blocks, (files.Block("PDF2-L1", "TODO revision"),))
        result = subprocess.run([sys.executable, str(SCRIPTS / "sjekk_innlevering.py"), str(path),
                                 "--complete", "--anonymous"], capture_output=True)
        self.assertEqual(result.returncode, 1, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual((report["scope"], report["gaps"]), ("partial", ["PDF1"]))
        self.assertEqual([r["code"] for r in report["review"]], ["draft_marker", "pdf_author"])
        self.assertNotIn(b"Private", result.stdout)
        self.assertEqual(before, path.read_bytes())

    def test_flat_text_cannot_reliably_exclude_headings_or_table_cells(self):
        self.path.write_text("Title\nText", encoding="utf-8")
        for key in ("include_headings", "include_tables"):
            plan = {"words": {key: False, "max": 10}}
            result = submission.audit(files.read_manuscript(self.path), plan, complete=True)
            self.assertEqual(result["words"]["status"], "unknown")
            self.assertIn({"code": "word_scope_unsupported"}, result["review"])

    def test_human_reports_name_follow_up_actions_without_echoing_the_values(self):
        self.path.write_text("Private writer@example.org TODO", encoding="utf-8")
        for language, expected in (("nb", "Sjekk mulig e-postadresse."), ("en", "Inspect a possible email address.")):
            args = [sys.executable, "-S", "-X", "utf8", str(SCRIPTS / "sjekk_innlevering.py"), str(self.path),
                    "--text", language, "--anonymous"]
            result = subprocess.run(args, encoding="utf-8", capture_output=True)
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertIn("L1 · " + expected, result.stdout)
            self.assertNotIn("Private", result.stdout)
            self.assertNotIn("@", result.stdout)
