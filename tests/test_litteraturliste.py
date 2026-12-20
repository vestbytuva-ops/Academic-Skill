"""Reopen editable references and compare the visible text with the checked previews."""

import json
import shutil
import subprocess
import sys
import unittest
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile

from docx import Document
from docx.shared import Inches

SKILL = Path(__file__).resolve().parents[1] / "skills/academic-skill"
with patch.object(sys, "path", [str(SKILL / "scripts"), *sys.path]):
    import litteraturliste_docx as word
    import referansestil as styles
    import sjekk_referanser as cli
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


class Export(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.output = self.folder / "My list.docx"
        self.items = SKILL / "assets/referansestil/kilder.json"

    def invoke(self, *args, code, packages=True):
        cmd = [sys.executable, "-B", "-X", "utf8"]
        if not packages:
            cmd.append("-S")
        cmd.extend([str(SKILL / "scripts/sjekk_referanser.py"), str(self.items), *args])
        result = subprocess.run(cmd, cwd=self.folder, capture_output=True)
        self.assertEqual(result.returncode, code, (result.stdout, result.stderr))
        self.assertNotIn(b"Traceback", result.stderr)
        return result

    def test_requires_style_and_new_word_path_before_running_renderer(self):
        self.invoke("--bibliography-out", self.output, code=2)
        self.assertFalse(self.output.exists())
        self.invoke("--style", "apa7", "--bibliography-out", "references.pdf", code=2)
        self.output.write_bytes(b"original")
        result = self.invoke("--style", "apa7", "--bibliography-out", self.output, code=2)
        self.assertIn(b"new .docx", result.stderr)
        self.assertEqual(self.output.read_bytes(), b"original")

    def test_collision_during_publication_preserves_the_other_file(self):
        self.output.write_bytes(b"original")
        with patch.object(word, "build", return_value=b"new"), self.assertRaises(FileExistsError):
            cli.write_bibliography(self.output, {}, {})
        self.assertEqual(self.output.read_bytes(), b"original")
        self.assertEqual(list(self.folder.iterdir()), [self.output])

    def test_missing_key_keeps_diagnostics_and_skips_word_dependency(self):
        doc = {"pandoc-api-version": [1, 22], "meta": {},
               "blocks": [{"t": "Cite", "c": [[{"citationId": "missing"}], []]}]}
        source = self.folder / "document.json"
        source.write_text(json.dumps(doc), encoding="utf-8")
        result = self.invoke("--style", "ieee", "--document", source, "--bibliography-out", self.output,
                             code=1, packages=False)
        report = json.loads(result.stdout)
        self.assertFalse(report["bibliography_written"])
        self.assertEqual(report["missing"], {"missing": ["block 1"]})
        self.assertFalse(self.output.exists())

    @unittest.skipUnless(shutil.which("pandoc"), "Pandoc is optional")
    def test_word_dependency_is_required_only_for_export(self):
        result = self.invoke("--style", "harvard", "--bibliography-out", self.output, code=2, packages=False)
        self.assertIn(b"python-docx", result.stderr)
        self.assertFalse(self.output.exists())
        self.invoke("--style", "harvard", "--preview", code=0, packages=False)

    @unittest.skipUnless(shutil.which("pandoc"), "Pandoc is optional")
    def test_export_and_anonymous_review_of_same_document(self):
        result = self.invoke("--style", "apa7", "--language", "nn", "--bibliography-out", self.output, code=0)
        report = json.loads(result.stdout)
        self.assertTrue(report["bibliography_written"])
        doc = Document(self.output)
        self.assertEqual(doc.paragraphs[0].text, "Referansar")
        self.assertEqual([p.text for p in doc.paragraphs[1:]],
                         [row["text"] for row in report["preview"]["bibliography"]])
        cmd = [sys.executable, "-B", "-S", str(SKILL / "scripts/sjekk_innlevering.py"),
               str(self.output), "--anonymous"]
        self.assertFalse(json.loads(subprocess.check_output(cmd))["review"])
