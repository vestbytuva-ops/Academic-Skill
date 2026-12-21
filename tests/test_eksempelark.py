"""Keep the standalone Excel teaching example in sync with the fictional CSV."""

import csv
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "skills/academic-skill/assets/litteraturmatrise.csv"
BOOK = ROOT / "assets/readme/litteraturmatrise.xlsx"


class TeachingExample(unittest.TestCase):
    def test_observations_match_the_source_cells_and_each_ratio_references_its_own_row(self):
        with DATA.open(encoding="utf-8-sig", newline="") as data:
            observations = list(csv.DictReader(data, delimiter=";"))
        with ZipFile(BOOK) as book:
            self.assertIsNone(book.testzip())
            self.assertFalse(any("externalLinks/" in f or f.endswith(".bin") for f in book.namelist()))
            sheet = ET.fromstring(book.read("xl/worksheets/sheet1.xml"))
            shared = ["".join(item.itertext()) for item in ET.fromstring(book.read("xl/sharedStrings.xml"))]
        values, formulas = {}, {}
        for cell in sheet.findall(".//{*}c"):
            addr = cell.attrib["r"]
            self.assertNotEqual(cell.get("t"), "e", addr)
            value = cell.findtext("{*}v")
            if value is not None:
                values[addr] = shared[int(value)] if cell.get("t") == "s" else value
            if cell.find("{*}f") is not None:
                formulas[addr] = cell.findtext("{*}f")
        self.assertIn("Fiktiv", values["B3"])
        self.assertEqual(len(observations), 3)
        for i, row in enumerate(observations, 6):
            with self.subTest(row=i):
                pair = int(row["numerator"]), int(row["denominator"])
                self.assertEqual(values[f"B{i}"], row["timepoint"])
                self.assertEqual(values[f"C{i}"], row["outcome"])
                self.assertEqual((int(values[f"D{i}"]), int(values[f"E{i}"])), pair)
                self.assertIn(f"D{i}/E{i}", formulas[f"F{i}"])
                self.assertAlmostEqual(float(values[f"F{i}"]), pair[0] / pair[1])
                self.assertEqual(values[f"G{i}"].strip(), f"{row['report_id']} · {row['location'].lower()}")
        self.assertEqual(int(values["C10"]), int(values["E7"]) - int(values["D7"]))
        self.assertIn("E7-D7", formulas["C10"])
        self.assertIn("D7<>E8", formulas["C11"])
