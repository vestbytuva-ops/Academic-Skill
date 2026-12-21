"""Exercise the extraction command in an isolated user directory."""

import json
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

SKILL = Path(__file__).resolve().parents[1] / "skills/academic-skill"


class Command(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.csv = self.root / "Mine funn.csv"
        self.md = self.root / "Funn.md"

    def invoke(self, *args, code=0):
        cmd = [sys.executable, "-B", "-S", "-X", "utf8", str(SKILL / "scripts/sjekk_litteraturmatrise.py"),
               str(SKILL / "assets/litteraturutvalg.json"), *args]
        result = subprocess.run(cmd, cwd=self.root, capture_output=True)
        self.assertEqual(result.returncode, code, (result.stderr, result.stdout))
        self.assertNotIn(b"Traceback", result.stderr)
        if code == 2:
            self.assertEqual(result.stdout, b"")
            return
        self.assertNotIn(b"Ordliste", result.stdout)
        return json.loads(result.stdout)

    def test_blank_template_is_a_valid_work_in_progress_and_existing_files_survive(self):
        info = self.invoke("--template", self.csv, "--delimiter", "comma")
        self.assertEqual((info["studies"], info["reports"], info["rows"]), (1, 2, 2))
        original = self.csv.read_bytes()
        self.assertIn(b'"study_id","report_id"', original)
        self.invoke("--template", self.csv, code=2)
        args = ["--matrix", self.csv, "--markdown", self.md]
        review = self.invoke(*args, "--language", "nn", code=1)
        self.assertEqual(review["unclassified"], 2)
        self.assertTrue(review["markdown_written"])
        table = self.md.read_text(encoding="utf-8")
        self.assertIn("Ikkje fylt ut", table)
        self.invoke(*args, "--language", "en", code=2)
        self.assertEqual(self.md.read_text(encoding="utf-8"), table)
        self.assertEqual(self.csv.read_bytes(), original)

    def test_invalid_combinations_write_nothing(self):
        for args in (("--template", self.csv, "--markdown", self.md), ("--template", self.md),
                     ("--template", self.csv, "--ledger", self.md), ("--template", self.csv, "--language", "en"),
                     ("--matrix", self.csv, "--source", "A1", self.md), ("--matrix", self.csv, "--delimiter", "comma")):
            with self.subTest(args=args):
                self.invoke(*args, code=2)
                self.assertFalse(self.csv.exists() or self.md.exists())
