"""Verify the geometry, visible numbers and file boundaries of the editable SVG."""

import json
import subprocess
import sys
import unittest
from copy import deepcopy
from decimal import Decimal
from itertools import pairwise
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from xml.etree import ElementTree as ET

SKILL = Path(__file__).resolve().parents[1] / "skills/academic-skill"
with patch.object(sys, "path", [str(SKILL / "scripts"), *sys.path]):
    import lag_intervallfigur as plot


class IntervalFigure(unittest.TestCase):
    def setUp(self):
        self.source = SKILL / "assets/intervallfigur.json"
        self.data = plot.read_json(self.source, parse_float=Decimal)

    def test_readme_preview_matches_the_bundled_plan(self):
        preview = SKILL.parents[1] / "assets/readme/intervallfigur.svg"
        self.assertEqual(ET.canonicalize(from_file=preview), ET.canonicalize(plot.render(self.data)))

    def test_endpoints_and_estimate_share_the_labeled_scale(self):
        svg = ET.fromstring(plot.render(self.data))
        axis = svg.find(".//*[@id='axis']")
        ticks = {int(t.text.replace("−", "-")): float(t.get("x")) for t in axis.findall("{*}text")}
        zero = ticks[0]
        step = ticks[1] - zero
        self.assertGreater(step, 0)
        self.assertEqual(float(axis.find("*[@id='reference']").get("x1")), zero)
        for i, row in enumerate(self.data["rows"], 1):
            group = svg.find(f".//*[@id='row-{i}']")
            bar = group.find("{*}line")
            dot = group.find("{*}circle")
            for field, coordinate in (("low", bar.get("x1")), ("estimate", dot.get("cx")), ("high", bar.get("x2"))):
                self.assertAlmostEqual(float(coordinate), zero + float(row[field]) * step, places=3)
        self.assertIn("−0.4 [−1.5 to 0.8]", " ".join(svg.find("{*}desc").text.split()))
        self.assertEqual(svg.find("{*}title").text, self.data["title"])
        self.assertEqual(svg.get("aria-labelledby"), "heading details")
        self.assertEqual(svg.findall(".//{*}image"), [])

    def test_english_text_and_xml_metacharacters_remain_plain_text(self):
        self.data.update(language="en", title="A & B <study>")
        self.data.pop("reference")
        self.data["rows"][0]["label"] = "<script> & 10 > 5"
        svg = ET.fromstring(plot.render(self.data))
        self.assertEqual(svg.find("{*}title").text, "A & B <study>")
        self.assertIn("<script> & 10 > 5", list(svg.itertext()))
        self.assertIsNone(svg.find(".//{*}script"))
        self.assertIsNone(svg.find(".//*[@id='reference']"))
        self.assertIn("−0.4 [−1.5 to 0.8]", " ".join(svg.find("{*}desc").text.split()))

    def test_localized_labels_match_the_description_and_keep_linear_coordinates(self):
        for language, connector, name, decimal in (
            ("nn", "til", "Referanseverdi", ","),
            ("de", "bis", "Referenzwert", ","),
            ("fr", "à", "Valeur de référence", ","),
            ("es", "a", "Valor de referencia", ","),
            ("pt-BR", "a", "Valor de referência", ","),
            ("en-GB", "to", "Reference value", "."),
        ):
            with self.subTest(language=language):
                data = dict(self.data, language=language, reference=0.5, rows=[
                    {"label": "A", "low": -0.5, "estimate": 0.25, "high": 1.25}])
                svg = ET.fromstring(plot.render(data))
                self.assertEqual(svg.get("{http://www.w3.org/XML/1998/namespace}lang"), language)
                self.assertIn(data["source"], list(svg.itertext()))
                visible = [" ".join(node.text.split()) for node in svg.findall(".//{*}text")]
                description = " ".join(svg.find("{*}desc").text.split())
                for expected in (f"0.25 [−0.5 {connector} 1.25]", f"{name} 0.5"):
                    self.assertIn(expected.replace(".", decimal), visible)
                    self.assertIn(expected.replace(".", decimal), description)
                axis = svg.find(".//*[@id='axis']")
                ticks = {node.text: float(node.get("x")) for node in axis.findall("{*}text")}
                reference = float(axis.find("*[@id='reference']").get("x1"))
                self.assertEqual(reference, ticks["0" + decimal + "5"])
                self.assertAlmostEqual(float(svg.find(".//{*}circle").get("cx")),
                                       (ticks["0"] + reference) / 2, places=3)

    def test_language_requires_a_known_code_and_defaults_to_bokmal(self):
        original = plot.render(dict(self.data, language="nb"))
        self.data.pop("language")
        self.assertEqual(plot.render(self.data), original)
        for language in ("unknown", None, ["de"]):
            with self.subTest(language=language), self.assertRaisesRegex(ValueError, "language"):
                plot.render(dict(self.data, language=language))

    def test_small_equal_and_negative_bounds_produce_an_ordered_scale(self):
        for lo, hi in [("0", "0"), ("7", "7"), ("-6", "-5.9999999"), ("-8", "-5"), ("0.001", "0.0075")]:
            values = [Decimal(lo), Decimal(hi)]
            ticks = plot.axis_ticks(values)
            self.assertGreater(len(ticks), 1)
            self.assertLessEqual(ticks[0], values[0])
            self.assertGreaterEqual(ticks[-1], values[1])
            self.assertEqual(len(ticks), len(set(ticks)))
            self.assertEqual(len({b - a for a, b in pairwise(ticks)}), 1)

    def test_long_axis_label_and_source_expand_instead_of_clipping(self):
        original = ET.fromstring(plot.render(self.data))
        for field in ("axis", "title", "interval", "category", "source"):
            svg = ET.fromstring(plot.render(dict(self.data, **{field: "W" * 95})))
            self.assertGreater(int(svg.get("width")), int(original.get("width")))

    def test_rejects_ambiguous_or_unrenderable_values(self):
        for change in ({"low": 3}, {"high": -4}, {"estimate": None}, {"estimate": True},
                       {"high": float("inf")}, {"low": -1e200}, {"label": "\x00"}, {"label": self.data["rows"][-1]["label"]}):
            data = deepcopy(self.data)
            data["rows"][0].update(change)
            with self.subTest(change=change), self.assertRaises(ValueError):
                plot.render(data)

    def test_cli_protects_existing_files_and_rejects_invalid_plans(self):
        with TemporaryDirectory() as directory:
            target = Path(directory) / "plot.svg"
            command = [sys.executable, "-B", "-X", "utf8", str(SKILL / "scripts/lag_intervallfigur.py")]
            source = Path(directory) / "bad.json"
            source.write_text(json.dumps({"rows": []}), encoding="utf-8")
            result = subprocess.run([*command, source, target], capture_output=True)
            self.assertEqual(result.returncode, 2)
            self.assertFalse(target.exists())
            subprocess.run([*command, self.source, target], capture_output=True, check=True)
            self.assertEqual(target.read_bytes(), plot.render(self.data))
            target.write_bytes(b"original")
            result = subprocess.run([*command, self.source, target], capture_output=True)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(target.read_bytes(), b"original")
