"""Exercise local engine selection and export without requiring TeX in CI."""

from importlib import util
from pathlib import Path
from subprocess import CompletedProcess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch


SCRIPT = Path(__file__).resolve().parents[1] / "skills/academic-skill/scripts/bygg_latex.py"
SPEC = util.spec_from_file_location("latex", SCRIPT)
latex = util.module_from_spec(SPEC)
SPEC.loader.exec_module(latex)


class LatexBuild(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        root = Path(directory.name)
        self.source = root / "my manuscript.tex"
        self.source.write_text(r"\documentclass{article}", encoding="utf-8")
        self.output = root / "preview.pdf"

    def test_auto_falls_back_with_an_isolated_build_directory(self):
        def engine(command, **options):
            self.assertTrue(options["cwd"].samefile(self.source.parent))
            if command[0] == "tectonic":
                self.assertIn("--only-cached", command)
                self.assertIn("--untrusted", command)
                return CompletedProcess(command, 1, "", "missing formats")
            self.assertIn("-norc", command)
            self.assertIn("-latexoption=-no-shell-escape", command)
            build_dir = Path(next(arg.split("=", 1)[1] for arg in command if arg.startswith("-outdir=")))
            (build_dir / "my manuscript.pdf").write_bytes(b"%PDF-test")
            (build_dir / "my manuscript.log").write_text(
                "LaTeX Warning: There were undefined references.\n", encoding="utf-8"
            )
            return CompletedProcess(command, 0, "", "")

        with patch.object(latex, "which", side_effect=lambda name: name), \
                patch.object(latex.subprocess, "run", side_effect=engine):
            self.assertEqual(latex.compile_tex(self.source, self.output),
                             ("latexmk", ["LaTeX Warning: There were undefined references."]))
        self.assertEqual(self.output.read_bytes(), b"%PDF-test")

    def test_existing_pdf_is_preserved(self):
        self.output.write_bytes(b"previous file")
        with self.assertRaisesRegex(ValueError, "new .pdf"):
            latex.compile_tex(self.source, self.output)
        self.assertEqual(self.output.read_bytes(), b"previous file")
