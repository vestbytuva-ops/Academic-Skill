"""Reopen editable references and compare the visible text with the checked previews."""

import json
import shutil
import sys
import unittest
from io import BytesIO
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

from docx import Document
from docx.shared import Inches

SKILL = Path(__file__).resolve().parents[1] / "skills/academic-skill"
with patch.object(sys, "path", [str(SKILL / "scripts"), *sys.path]):
    import litteraturliste_docx as word
    import referansestil as styles
    import stilvisning as preview


class Bibliography(unittest.TestCase):
    def test_italic_runs_hanging_indents_and_no_author_identity(self):
        text = [{"t": "Emph", "c": [{"t": "Str", "c": "Title"}]}]
        entry = {"t": "Div", "c": [[], [{"t": "Para", "c": text}]]}
        output = {"blocks": [{"t": "Div", "c": [[], [entry]]}]}
        report = {"style": {"key": "apa7"}, "preview": {"locale": "nn-NO", "bibliography": [{"text": "Title"}]}}
        doc = Document(BytesIO(word.build(output, report)))
        title, first = doc.paragraphs
        self.assertEqual((title.style.name, title.text), ("Title", "Referansar"))
        self.assertEqual((first.text, first.runs[0].italic), ("Title", True))
        self.assertEqual(first.style.paragraph_format.first_line_indent, Inches(-0.5))
        self.assertEqual(first.style.paragraph_format.line_spacing, 2.0)
        self.assertFalse(doc.core_properties.author or doc.core_properties.last_modified_by)
        report["preview"]["bibliography"][0]["text"] = "A different title"
        with self.assertRaisesRegex(ValueError, "differs"):
            word.build(output, report)

    def test_misleading_link_labels_are_printed_as_text_only(self):
        doc = Document()
        p = doc.add_paragraph()
        for uri in ("file:///private", "https://example.org/private"):
            word.append_text(p, [{"t": "Link", "c": [[], [{"t": "Str", "c": "Label"}], [uri, ""]]}])
        self.assertEqual(p.text, "LabelLabel")
        self.assertFalse(p.hyperlinks)

    @unittest.skipUnless(shutil.which("pandoc"), "Pandoc is optional")
    def test_native_entries_preserve_citation_order_markup_and_doi_links(self):
        items = json.loads((SKILL / "assets/referansestil/kilder.json").read_text(encoding="utf-8"))
        for key in styles.STYLES:
            with self.subTest(style=key):
                report = styles.inspect(items, key)
                generated = preview.add_preview(items, None, report, "en")
                raw = word.build(generated, report)
                doc = Document(BytesIO(raw))
                self.assertEqual(doc.paragraphs[0].text, "References")
                paras = doc.paragraphs[1:]
                self.assertEqual(len(paras), 3)
                for p, row in zip(paras, report["preview"]["bibliography"], strict=True):
                    self.assertEqual(p.text.split(), row["text"].split())
                if key in ("ieee", "vancouver"):
                    self.assertIn("\t", paras[0].text)
                if key == "apa7":
                    self.assertTrue(any(r.italic for r in paras[0].runs))
                    self.assertEqual(paras[-1].hyperlinks[0].url, "https://doi.org/10.0000/example-follow")
                with ZipFile(BytesIO(raw)) as package:
                    self.assertNotIn("word/comments.xml", package.namelist())
                    self.assertIsNone(package.testzip())
