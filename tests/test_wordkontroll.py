"""Run the submission reader on temporary Word documents and minimal XML fixtures."""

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
