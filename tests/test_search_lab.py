"""Test the algorithm, independent answer validator and boundaries of the teaching interface."""
from bisect import bisect_left
from itertools import combinations_with_replacement
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[1] / "skills/academic-skill/scripts/search_lab.py"
with patch.object(sys, "path", [str(SCRIPT.parent), *sys.path]):
    import search_lab as lab


class SearchLab(unittest.TestCase):
    def test_every_step_preserves_partition_and_strictly_reduces_interval(self):
        for size in range(9):
            for data in combinations_with_replacement(range(-2, 3), size):
                for target in range(-3, 4):
                    index = bisect_left(data, target)
                    result = lab.trace(list(data), target)
                    self.assertEqual((result["index"], result["found"]), (index, target in data))
                    self.assertLessEqual(result["probes"], size.bit_length())
                    lo, hi = 0, size
                    for row in result["steps"]:
                        self.assertEqual((row["lo"], row["hi"]), (lo, hi))
                        self.assertTrue(lo <= row["mid"] < hi)
                        self.assertEqual(row["value"], data[row["mid"]])
                        left, right = row["next_lo"], row["next_hi"]
                        self.assertTrue(lo <= left <= index <= right <= hi)
                        self.assertLess(right - left, hi - lo)
                        lo, hi = left, right
                    self.assertEqual((lo, hi), (index, index))

    def test_input_contract(self):
        for values, target in [([1, 0], 1), ([False, 1], 0), ([0], True), ([], 2.0), ("12", 2)]:
            with self.assertRaises(ValueError):
                lab.trace(values, target)
        for size in (True, -1, 1000001):
            with self.assertRaises(ValueError):
                lab.compare(size)

    def test_counts_include_real_best_and_worst_linear_cases(self):
        for n in (0, 1, 3, 7, 31, 32, 33, 1024):
            first, middle, after = lab.compare(n)["cases"]
            self.assertEqual((first["linear_probes"], after["linear_probes"]), (min(n, 1), n))
            self.assertEqual(middle["index"], n // 2)
            self.assertEqual(first["binary_probes"], n.bit_length())
            self.assertEqual(after["index"], n)

    def test_check_detects_every_wrong_index_without_executing_a_submission(self):
        good = {key: bisect_left(a, t) for key, a, t in lab.CASES}
        self.assertEqual(lab.check(good)["failures"], [])
        for key, values, _ in lab.CASES:
            for pos in range(-1, len(values) + 2):
                if pos != good[key]:
                    failure, = lab.check({**good, key: pos})["failures"]
                    self.assertEqual(failure["id"], key)
                    self.assertEqual(set(failure), {"id", "reason"})
        for answers in ({}, {**good, "bad": 1}, {**good, "empty": False}, {**good, "below": "0"}):
            with self.assertRaises(ValueError):
                lab.check(answers)

    def test_cli_from_arbitrary_working_directory(self):
        with TemporaryDirectory() as folder:
            def run(*args):
                return subprocess.run([sys.executable, "-B", "-S", SCRIPT, *args], cwd=folder,
                                      capture_output=True, timeout=20)
            cases = json.loads(run("inputs").stdout)
            self.assertTrue(all(set(row) == {"values", "target", "id"} for row in cases))
            answers = {i["id"]: bisect_left(i["values"], i["target"]) for i in cases}
            file = Path(folder) / "answers.json"
            for expected in (0, 1, 2):
                file.write_text(json.dumps(answers) if expected != 2 else '{"empty":1,"empty":2}', encoding="utf-8")
                self.assertEqual(run("check", file).returncode, expected)
                answers["empty"] = 1
            self.assertEqual(json.loads(run("trace", "4", "2", "4", "4").stdout)["index"], 1)
            self.assertEqual(json.loads(run("compare", "7").stdout)["cases"][2]["linear_probes"], 7)
