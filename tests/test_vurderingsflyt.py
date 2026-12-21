"""Drive the two-reader workflow from outside the installed skill directory."""

import csv
import json
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

SKILL = Path(__file__).resolve().parents[1] / "skills/academic-skill"


def read_csv(path, delimiter=";"):
    with path.open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file, delimiter=delimiter))


def write_csv(path, rows, delimiter=";"):
    with path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0], delimiter=delimiter)
        writer.writeheader()
        writer.writerows(rows)


class ReviewWorkflow(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.log = self.root / "selection.json"
        self.left = self.root / "first reader.csv"
        self.right = self.root / "second reader.csv"
        self.data = json.loads((SKILL / "assets/litteraturutvalg.json").read_text(encoding="utf-8"))
        for i in (1, 2):
            row = self.data["records"][i]
            row.pop("reason")
            row["status"] = "pending_screen"
        self.log.write_text(json.dumps(self.data), encoding="utf-8")

    def invoke(self, *args, stage="screen", code=0):
        cmd = [sys.executable, "-S", "-B", "-X", "utf8", str(SKILL / "scripts/sammenlign_vurderinger.py"),
               str(self.log), "--stage", stage, *args]
        result = subprocess.run(cmd, cwd=self.root, capture_output=True)
        self.assertEqual(result.returncode, code, (result.stderr, result.stdout))
        self.assertNotIn(b"Traceback", result.stderr)
        if code == 2:
            self.assertFalse(result.stdout)
            return result.stderr
        return json.loads(result.stdout)

    def test_reordered_rows_and_delimiters_produce_private_paired_results(self):
        before = self.log.read_bytes()
        self.assertEqual(self.invoke("--template", self.left)["assigned"], 2)
        self.invoke("--template", self.right, "--delimiter", "comma")
        rows = read_csv(self.left)
        self.assertEqual(rows, read_csv(self.right, ","))
        self.assertEqual(self.invoke("--reviews", self.left, self.right, code=1)["pairs"]["missing_both"], 2)
        rows[0].update(decision="exclude", reason="Private reason")
        rows[1].update(decision="include")
        write_csv(self.left, rows)
        write_csv(self.right, rows[::-1], ",")
        result = self.invoke("--reviews", self.left, self.right)
        self.assertEqual(result["initial_agreement"]["kappa"], 1)
        rows[1].update(decision="exclude", reason="Private note")
        write_csv(self.right, rows[::-1], ",")
        result = self.invoke("--reviews", self.left, self.right, code=1)
        self.assertNotIn("Private", str(result))
        self.assertEqual(result["review"][0]["id"], "A3")
        self.assertEqual(self.log.read_bytes(), before)

    def test_invalid_invocations_cannot_overwrite_input(self):
        before = self.log.read_bytes()
        self.invoke("--template", self.log, code=2)
        self.invoke("--template", self.left, stage="full_text", code=2)
        self.assertFalse(self.left.exists())
        self.invoke("--template", self.left)
        self.invoke("--template", self.left, code=2)
        self.invoke("--reviews", self.left, self.left, code=2)
        self.assertEqual(self.log.read_bytes(), before)
