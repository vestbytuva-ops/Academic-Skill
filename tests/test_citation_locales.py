"""Compare localized citeproc output with the editable bibliography users receive."""

import json
import os
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from docx import Document
from docx.oxml.ns import qn

SKILL = Path(__file__).resolve().parents[1] / "skills/academic-skill"
SAMPLE = SKILL / "assets/referansestil"
CLI = [sys.executable, "-B", "-X", "utf8", str(SKILL / "scripts/sjekk_referanser.py")]
COMMAND = [*CLI, str(SAMPLE / "kilder.json"), "--style", "harvard"]
with patch.object(sys, "path", [str(SKILL / "scripts"), *sys.path]):
    import stildata


class CitationLocales(unittest.TestCase):
    def test_both_cli_aliases_and_full_tags_resolve_to_known_locales(self):
        for tag, locale in stildata.LOCALES.items():
            self.assertEqual(stildata.LANGUAGES[tag], tag)
            if locale.alias:
                self.assertEqual(stildata.LANGUAGES[locale.alias], tag)
        self.assertEqual(set(stildata.LANGUAGES.values()), set(stildata.LOCALES))

    def test_an_unsupported_locale_cannot_silently_produce_a_different_language(self):
        with TemporaryDirectory() as folder:
            filename = Path(folder) / "references.docx"
            result = subprocess.run(COMMAND + ["--language", "xx-XX", "--bibliography-out", str(filename)],
                                    capture_output=True, cwd=folder)
            self.assertEqual(result.returncode, 2)
            self.assertIn(b"--language", result.stderr)
            self.assertFalse(filename.exists())

    def test_paper_size_requires_an_export(self):
        result = subprocess.run(COMMAND + ["--preview", "--paper-size", "a4"], capture_output=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn(b"--paper-size requires --bibliography-out", result.stderr)

    def test_non_latin_keys_round_trip_through_a_legacy_console_without_pandoc(self):
        with TemporaryDirectory() as folder:
            items = json.loads((SAMPLE / "kilder.json").read_bytes())
            items[0]["id"] = "調査‑2024"
            source = Path(folder) / "sample.json"
            source.write_text(json.dumps(items), encoding="utf-8")
            command = [*CLI, str(source), "--style", "harvard"]
            result = subprocess.check_output(command, cwd=folder, env={**os.environ, "PYTHONIOENCODING": "cp1252"})
            self.assertEqual(json.loads(result)["sequence"]["first_use"][0], items[0]["id"])

    @unittest.skipUnless(shutil.which("pandoc"), "Pandoc is optional")
    def test_legacy_default_and_explicit_languages_render_native_word_entries(self):
        cases = [
            (None, "nb-NO", "og", "Referanser"),
            ("nb", "nb-NO", "og", "Referanser"),
            ("nn", "nn-NO", "og", "Referansar"),
            ("en", "en-US", "and", "References"),
            ("en-US", "en-US", "and", "References"),
            ("en-GB", "en-GB", "and", "References"),
            ("es", "es-ES", "y", "Referencias"),
            ("fr", "fr-FR", "et", "Références"),
            ("de", "de-DE", "und", "Literaturverzeichnis"),
            ("pt-BR", "pt-BR", "e", "Referências"),
            ("pt-PT", "pt-PT", "e", "Referências"),
        ]
        self.assertEqual({row[1] for row in cases}, set(stildata.LOCALES))
        with TemporaryDirectory() as folder:
            for key, tag, conjunction, title in cases:
                with self.subTest(language=key):
                    output = Path(folder) / f"list-{key}.docx"
                    cmd = COMMAND + ["--markdown", str(SAMPLE / "manus.md"), "--bibliography-out", str(output)]
                    if key:
                        cmd.extend(["--language", key])
                    if key == "en-US":
                        cmd.extend(["--paper-size", "a4"])
                    elif key == "fr":
                        cmd.extend(["--paper-size", "letter"])
                    report = json.loads(subprocess.check_output(cmd, cwd=folder))
                    self.assertTrue(report["bibliography_written"])
                    rows = report["preview"]
                    self.assertEqual(rows["locale"], tag)
                    self.assertIn(f"Solheim {conjunction} Li", rows["citations"][0]["text"])
                    self.assertEqual(rows["citations"][0]["text"], rows["citations"][-1]["text"])
                    self.assertEqual([row["id"] for row in rows["bibliography"]], ["design", "using", "follow"])
                    doc = Document(output)
                    width, height = (215.9, 279.4) if key in ("en", "fr") else (210, 297)
                    self.assertAlmostEqual(doc.sections[0].page_width.mm, width, delta=0.02)
                    self.assertAlmostEqual(doc.sections[0].page_height.mm, height, delta=0.02)
                    self.assertEqual(doc.core_properties.language, tag)
                    lang, = doc.styles.element.xpath("./w:docDefaults/w:rPrDefault/w:rPr/w:lang")
                    self.assertEqual(lang.get(qn("w:val")), tag)
                    self.assertEqual(doc.paragraphs[0].text, title)
                    self.assertEqual([p.text for p in doc.paragraphs[1:]], [r["text"] for r in rows["bibliography"]])
                    self.assertIn("Who answered the follow-up survey?", doc.paragraphs[-1].text)
