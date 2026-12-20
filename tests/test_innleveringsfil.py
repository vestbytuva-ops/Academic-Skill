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
