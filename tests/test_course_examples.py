"""Compare language examples to independent results. Use optional runtimes when installed."""
from bisect import bisect_left
from contextlib import closing
import csv
import json
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

SKILL = Path(__file__).resolve().parents[1] / "skills/academic-skill"
CODE = SKILL / "assets/code"
with patch.object(sys, "path", [str(SKILL / "scripts"), *sys.path]):
    from search_lab import CASES


def fixture():
    with (CODE / "scores.csv").open(encoding="utf-8") as data:
        return [(row["person"], row["wave"], int(row["score"])) for row in csv.DictReader(data)]


def pairs(rows):
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("""CREATE TABLE scores (person TEXT NOT NULL, wave TEXT NOT NULL,
                       score REAL, UNIQUE(person, wave), CHECK (wave IN ('before', 'after')))""")
        db.executemany("INSERT INTO scores VALUES (?,?,?)", rows)
        return db.execute((CODE / "paired.sql").read_text(encoding="utf-8")).fetchone()


class CourseExamples(unittest.TestCase):
    def test_paired_sql(self):
        rows = fixture()
        self.assertEqual(pairs(rows), (2, 2, 2.0))
        self.assertEqual(pairs(reversed(rows)), (2, 2, 2.0))
        self.assertEqual(pairs(rows[1:]), (1, 3, -1.0))
        self.assertEqual(pairs([*rows, ("D", "before", None)]), (2, 2, 2.0))
        self.assertEqual(pairs(rows[:3]), (0, 3, None))
        self.assertEqual(pairs([]), (0, 0, None))
        with self.assertRaises(sqlite3.IntegrityError):
            pairs([*rows, rows[0]])

    @unittest.skipUnless(shutil.which("node"), "Requires Node.js")
    def test_js(self):
        source = """import { lowerBound } from './lower-bound.mjs';
        const cases = JSON.parse(process.argv[1]);
        console.log(JSON.stringify(cases.map(([, a, t]) => lowerBound(a, t))));"""
        output = subprocess.check_output(["node", "--input-type=module", "-e", source,
                                          json.dumps(CASES)], cwd=CODE, timeout=30)
        self.assertEqual(json.loads(output), [bisect_left(a, t) for _, a, t in CASES])

    @unittest.skipUnless(shutil.which("javac") and shutil.which("java"), "Requires a JDK")
    def test_java(self):
        statements = [f'System.out.println(LowerBound.index(new int[]{{{",".join(map(str, a))}}}, {t}));'
                      for _, a, t in CASES]
        with TemporaryDirectory() as temp:
            target = Path(temp) / "TestIndex.java"
            target.write_text("class TestIndex { public static void main(String[] args) {"
                              + " ".join(statements) + "}}", encoding="utf-8")
            subprocess.run(["javac", "-d", temp, CODE / "LowerBound.java", target],
                           cwd=temp, check=True, timeout=45, capture_output=True)
            result = subprocess.check_output(["java", "-cp", temp, "TestIndex"], cwd=temp, timeout=45)
        self.assertEqual(list(map(int, result.split())), [bisect_left(a, t) for _, a, t in CASES])

    @unittest.skipUnless(shutil.which("Rscript"), "Requires R")
    def test_r(self):
        with TemporaryDirectory() as temp:
            shutil.copyfile(CODE / "paired.R", Path(temp) / "paired.R")
            rows = fixture()
            for data in (rows, rows[::-1], rows[1:], rows[:3], [*rows, rows[0]]):
                with (Path(temp) / "scores.csv").open("w", newline="", encoding="utf-8") as file:
                    output = csv.writer(file)
                    output.writerow(["person", "wave", "score"])
                    output.writerows(data)
                run = subprocess.run(["Rscript", "--vanilla", "paired.R"], cwd=temp,
                                     timeout=30, capture_output=True, text=True)
                if len(data) > len(rows):
                    self.assertNotEqual(run.returncode, 0)
                    continue
                self.assertEqual(run.returncode, 0, run.stderr)
                _, n, missing, estimate = run.stdout.splitlines()[-1].split()
                self.assertEqual((int(n), int(missing), None if estimate == "NA" else float(estimate)),
                                 pairs(data))
