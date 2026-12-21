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

    def test_from_two_reviews_to_a_new_log_without_changing_the_inputs(self):
        self.invoke("--template", self.left)
        self.invoke("--template", self.right)
        pair = ["--reviews", self.left, self.right]
        sheet = self.root / "draft.csv"
        draft = self.invoke(*pair, "--decision-sheet", sheet, code=1)
        self.assertFalse(draft["decision_sheet_written"])
        self.assertFalse(sheet.exists())
        rows = read_csv(self.left)
        rows[0].update(decision="include")
        rows[1].update(decision="exclude", reason="Age")
        write_csv(self.left, rows)
        rows[0].update(decision="uncertain", reason="Missing details")
        write_csv(self.right, rows)
        draft = self.invoke(*pair, "--decision-sheet", sheet, code=1)
        self.assertTrue(draft["decision_sheet_written"])
        self.assertEqual(draft["initial_agreement"]["n"], 1)
        output = self.root / "result.json"
        apply = [*pair, "--decisions", sheet, "--output", output]
        self.invoke(*apply, code=2)
        self.assertFalse(output.exists())
        rows = read_csv(sheet)
        rows[0].update(decision="include", rationale="Read full text")
        write_csv(sheet, rows)
        before = {p: p.read_bytes() for p in (self.left, self.right, self.log, sheet)}
        report = self.invoke(*apply)
        self.assertEqual(report["initial_agreement"], draft["initial_agreement"])
        self.assertEqual(report["initial_review"], draft["review"])
        self.assertEqual(report["remaining_checks"], 1)
        self.assertTrue(report["log_written"])
        self.assertEqual(report["flow"]["pending_retrieval"], 1)
        self.assertNotIn("Read full text", str(report))
        self.assertEqual(json.loads(output.read_bytes())["records"][1]["status"], "pending_retrieval")
        self.invoke(*apply, code=2)
        for path, original in before.items():
            self.assertEqual(path.read_bytes(), original)

    def test_no_partial_or_ambiguous_apply_commands(self):
        for args in (("--template", "a.csv", "--decision-sheet", "both.csv"),
                     ("--reviews", self.left, self.right, "--decisions", "both.csv"),
                     ("--reviews", self.left, self.right, "--output", "result.json")):
            self.invoke(*args, code=2)
        self.assertEqual(list(self.root.iterdir()), [self.log])

    def test_counts_only_output_does_not_expose_records_or_change_the_exit_code(self):
        folder = SKILL / "assets/samlesing"
        cmd = [sys.executable, "-B", "-S", "-X", "utf8", str(SKILL / "scripts/sammenlign_vurderinger.py"),
               str(folder / "start.json"), "--stage", "full_text", "--reviews",
               str(folder / "forste.csv"), str(folder / "andre.csv"), "--text", "nb"]
        result = subprocess.run(cmd, cwd=self.root, encoding="utf-8", capture_output=True)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("2/3 (66,7 %)", result.stdout)
        self.assertIn("44,4 %", result.stdout)
        self.assertIn("Cohens kappa · 0,400", result.stdout)
        for text in ("A1", "B2", "B3", "Skoleelever", "Glossary"):
            self.assertNotIn(text, result.stdout)
        self.invoke("--template", self.left, "--text", "en", code=2)
        self.assertFalse(self.left.exists())
