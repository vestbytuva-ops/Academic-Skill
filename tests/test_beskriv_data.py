"""Check CSV statistics, explicit parsing rules and privacy of local diagnostics."""

import io
import json
import subprocess
import sys
import unittest
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

SKILL = Path(__file__).resolve().parents[1] / "skills/academic-skill"
with patch.object(sys, "path", [str(SKILL / "scripts"), *sys.path]):
    import beskriv_data as stats


def run_cli(path, *args):
    return subprocess.run(
        [sys.executable, "-B", "-X", "utf8", str(SKILL / "scripts/beskriv_data.py"), str(path), *args],
        capture_output=True, encoding="utf-8",
    )


class DescriptiveStatistics(unittest.TestCase):
    def test_semicolon_and_decimal_comma_from_cli(self):
        result = run_cli(SKILL / "assets/maalinger.csv", "--delimiter", "semicolon", "--decimal", ",",
                         "--columns", "før", "etter", "--id", "enhet")
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(data["rows"], 6)
        self.assertEqual(set(data["columns"]), {"før", "etter"})
        before = data["columns"]["før"]
        self.assertEqual((before["n"], before["missing"], before["min"], before["mean"]), (5, 1, 0, 4))
        self.assertAlmostEqual(before["sample_sd"], (54.5 / 4) ** 0.5)
        self.assertEqual(data["columns"]["etter"]["mean"], 3)

    def test_bom_missing_codes_and_no_raw_id_in_output(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "data.csv"
            source = "id\tx\r\npersonA\tNA\r\npersonB\t-99\r\npersonC\t2.4e1\r\n"
            path.write_bytes(source.encode("utf-8-sig"))
            result = run_cli(path, "--delimiter", "tab", "--columns", "x", "--id", "id",
                             "--missing", "NA", "--missing", "-99")
            self.assertEqual(result.returncode, 0, result.stderr)
            values = json.loads(result.stdout)["columns"]["x"]
            self.assertEqual((values["n"], values["missing"], values["mean"]), (1, 2, 24))
            self.assertIsNone(values["sample_sd"])
            self.assertNotIn("person", result.stdout)
            self.assertEqual(path.read_bytes(), source.encode("utf-8-sig"))

    def test_missing_only_column_and_zero_variance(self):
        values = stats.describe(io.StringIO("a,b\n,0\n,0\n"), ["a", "b"])["columns"]
        a = values["a"]
        self.assertEqual((a.pop("n"), a.pop("missing")), (0, 2))
        self.assertTrue(all(item is None for item in a.values()))
        self.assertEqual(values["b"]["sample_sd"], 0)

    def test_inclusive_quartiles_are_interpolated(self):
        summary = stats.describe(io.StringIO("x\n3\n2\n1\n4\n"), ["x"])["columns"]["x"]
        self.assertEqual([summary[k] for k in ("q1", "median", "q3")],
                         [Decimal("1.75"), Decimal("2.5"), Decimal("3.25")])

    def test_ambiguous_headers_shape_and_keys(self):
        for raw in ("", "id,x\n", "id,x, x\np,1,2\n", "id,x,\np,1,\n", "id,y\np,1\n",
                    "id,x\np,1\np,2\n", "id,x\n,4\n", "id,x\np\n", "id,x\np,3,4\n"):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                stats.describe(io.StringIO(raw), ["x"], id_column="id")
        for columns in (["x", "x"], ["id"]):
            with self.subTest(columns=columns), self.assertRaisesRegex(ValueError, "distinct"):
                stats.describe(io.StringIO("id,x\n1,2\n"), columns, id_column="id")

    def test_does_not_guess_missing_codes_or_decimal_separator(self):
        for raw in ("nan", "-inf", "1e10000", "1e-400", "NA", "1_000", "1 234", "1,2", "=2+2"):
            with self.subTest(raw=raw), self.assertRaisesRegex(ValueError, "Line 2"):
                stats.describe(io.StringIO(f'x\n"{raw}"\n'), ["x"])
        with self.assertRaisesRegex(ValueError, "Line 2"):
            stats.describe(io.StringIO("x\n2.3\n"), ["x"], decimal=",")

    def test_json_export_does_not_collapse_distinct_large_observations(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "data.csv"
            for raw in ("9007199254740993", "1.123456789123456789", "1e-323"):
                path.write_text(f"x\n{raw}\n9007199254740992\n", encoding="utf-8")
                result = run_cli(path, "--columns", "x")
                self.assertEqual(result.returncode, 2)
                self.assertIn("precision", result.stderr)
                self.assertEqual(result.stdout, "")
            path.write_text("x\n999999999999998\n999999999999999\n", encoding="utf-8")
            result = run_cli(path, "--columns", "x")
            summary = json.loads(result.stdout)["columns"]["x"]
            self.assertEqual(summary["max"] - summary["min"], 1)

    def test_malformed_measurements_do_not_leak_cell_contents(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "data.csv"
            path.write_text("id,x\nPRIVATE_ID,PRIVATE_VALUE\n", encoding="utf-8")
            result = run_cli(path, "--columns", "x", "--id", "id")
            self.assertEqual(result.returncode, 2)
            self.assertNotIn("PRIVATE", result.stderr)
            self.assertNotIn("Traceback", result.stderr)
            self.assertEqual(result.stdout, "")

    def test_paired_uses_complete_rows_in_declared_order(self):
        for before, after, difference in (("før", "etter", 0.5), ("etter", "før", -0.5)):
            result = run_cli(SKILL / "assets/maalinger.csv", "--delimiter", "semicolon", "--decimal", ",",
                             "--paired", before, after, "--id", "enhet")
            self.assertEqual(result.returncode, 0, result.stderr)
            pair = json.loads(result.stdout)["pairs"]
            self.assertEqual((pair["before"], pair["after"]), (before, after))
            self.assertEqual((pair["before_only"], pair["after_only"], pair["neither"]), (1, 1, 0))
            change = pair["after_minus_before"]
            self.assertEqual((change["n"], change["missing"], change["mean"]), (4, 2, difference))

    def test_empty_pairs_are_not_zero_change(self):
        rows = io.StringIO("id,x,y\n1,,\n2,2,\n3,,1\n")
        pair = stats.describe(rows, ["x", "y"], id_column="id", paired=True)["pairs"]
        self.assertEqual(pair["neither"], 1)
        self.assertEqual(pair["after_minus_before"]["n"], 0)
        self.assertIsNone(pair["after_minus_before"]["mean"])

    def test_paired_requires_unique_id_column_and_two_measurements(self):
        for names, identifier in ((["x", "y"], None), (["x"], "id"), (["x", "y"], "id")):
            with self.subTest(names=names, identifier=identifier), self.assertRaises(ValueError):
                stats.describe(io.StringIO("id,x,y\na,1,2\na,2,3\n"), names, id_column=identifier, paired=True)

    def test_groups_retain_order_and_account_for_missing_labels(self):
        raw = "id,g,x\n1,02,3\n2,,4\n3,01,2\n4,02,5\n5,NA,\n"
        data = stats.describe(io.StringIO(raw), ["x"], by="g", id_column="id", missing=["NA"])
        groups = data["groups"]
        self.assertEqual([g["label"] for g in groups], ["02", None, "01"])
        self.assertEqual(sum(g["rows"] for g in groups), data["rows"])
        self.assertEqual(groups[0]["columns"]["x"]["mean"], 4)
        self.assertEqual(groups[1]["columns"]["x"]["missing"], 1)

    def test_group_option_keeps_paired_changes_separate(self):
        result = run_cli(SKILL / "assets/maalinger.csv", "--delimiter", "semicolon", "--decimal", ",",
                         "--paired", "før", "etter", "--id", "enhet", "--by", "gruppe")
        self.assertEqual(result.returncode, 0, result.stderr)
        a, b = json.loads(result.stdout)["groups"]
        self.assertEqual((a["pairs"]["before_only"], b["pairs"]["after_only"]), (1, 1))
        self.assertEqual(a["pairs"]["after_minus_before"]["min"], 0)
        self.assertEqual(b["pairs"]["after_minus_before"]["min"], -1)

    def test_groups_do_not_mask_a_duplicate_id(self):
        with self.assertRaisesRegex(ValueError, "duplicate row ID"):
            stats.describe(io.StringIO("id,g,x\n1,A,3\n1,B,1\n"), ["x"], by="g", id_column="id")

    def test_known_scale_bounds_include_incomplete_rows(self):
        result = run_cli(SKILL / "assets/maalinger.csv", "--delimiter", "semicolon", "--decimal", ",",
                         "--paired", "før", "etter", "--id", "enhet", "--bounds", "0", "10,0")
        self.assertEqual(result.returncode, 0, result.stderr)
        pairs = json.loads(result.stdout)["pairs"]
        self.assertEqual(pairs["after_minus_before"]["mean"], 0.5)
        bounds = pairs["all_rows_mean_change_bounds"]
        self.assertEqual(bounds, {"scale_min": 0, "scale_max": 10, "n": 6, "lower": -2.5, "upper": 5 / 6})

    def test_bounds_by_group_with_complete_and_wholly_missing_pairs(self):
        rows = io.StringIO("id,g,x,y\n1,A,0,-2\n2,B,NA,\n")
        groups = stats.describe(rows, ["x", "y"], id_column="id", paired=True, by="g",
                                missing=["NA"], bounds=(-2, 3))["groups"]
        a, b = [group["pairs"]["all_rows_mean_change_bounds"] for group in groups]
        self.assertEqual((a["lower"], a["upper"]), (-2, -2))
        self.assertEqual((b["lower"], b["upper"]), (-5, 5))

    def test_bounds_require_paired_measurements_on_the_declared_scale(self):
        for paired, bounds in [(False, (0, 10)), (True, (1, 1)), (True, (2, 1)), (True, (0, 1))]:
            with self.subTest(bounds=bounds), self.assertRaisesRegex(ValueError, "--bounds"):
                stats.describe(io.StringIO("id,x,y\n1,2,\n"), ["x", "y"], id_column="id",
                               paired=paired, bounds=bounds)
