"""Read back native Excel values, calculations and chart references."""

import importlib.util
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET
from zipfile import ZipFile


SCRIPT = Path(__file__).resolve().parents[1] / "skills/academic-skill/scripts/rapport_xlsx.py"
spec = importlib.util.spec_from_file_location("rapport_xlsx", SCRIPT)
rapport_xlsx = importlib.util.module_from_spec(spec)
with patch.object(sys, "path", [str(SCRIPT.parent), *sys.path]):
    spec.loader.exec_module(rapport_xlsx)

NS = {
    "s": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
    "c": "http://schemas.openxmlformats.org/drawingml/2006/chart",
}


@unittest.skipUnless(importlib.util.find_spec("xlsxwriter"), "requires optional XlsxWriter")
class ExcelReport(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "report.xlsx"
        self.data = {
            "title": "=1+1", "summary": "{=2+2}", "category": "Sted", "unit": "°C",
            "source": "Stasjonsmålinger", "series": ["Nord", "=Sør"],
            "rows": [["=Vinter", -3.5, 9], ["Vår", 0, 11], ["Høst", 11, 1]],
        }

    def generate(self):
        rapport_xlsx.write_xlsx(self.path, self.data)
        with ZipFile(self.path) as book:
            self.assertIsNone(book.testzip())
            def part(name):
                return ET.fromstring(book.read("xl/" + name + ".xml"))
            self.overview = part("worksheets/sheet1")
            self.raw = part("worksheets/sheet2")
            self.chart = part("charts/chart1")
            self.workbook = part("workbook")
            self.language = ET.fromstring(book.read("docProps/core.xml")).findtext(
                "{http://purl.org/dc/elements/1.1/}language")
            self.strings = ["".join(si.itertext()) for si in part("sharedStrings")]

    def cell(self, sheet, address):
        return sheet.find(f'.//s:c[@r="{address}"]', NS)

    def text_value(self, sheet, address):
        cell = self.cell(sheet, address)
        self.assertEqual(cell.get("t"), "s")
        return self.strings[int(cell.findtext("s:v", namespaces=NS))]

    def test_source_values_and_cached_live_formulas(self):
        self.generate()
        self.assertEqual(self.text_value(self.overview, "A1"), "=1+1")
        self.assertEqual(self.text_value(self.overview, "A2"), "{=2+2}")
        self.assertEqual(self.text_value(self.raw, "A6"), "=Vinter")
        self.assertEqual(self.text_value(self.raw, "C5"), "=Sør")
        self.assertIn(self.data["source"], self.text_value(self.raw, "A2"))
        self.assertEqual(self.text_value(self.raw, "B3"), "°C")
        self.assertEqual(self.raw.findall(".//s:f", NS), [])
        for row, (_, *numbers) in enumerate(self.data["rows"], 6):
            for col, expected in zip("BC", numbers):
                cell = self.cell(self.raw, f"{col}{row}")
                self.assertEqual(float(cell.findtext("s:v", namespaces=NS)), expected)
        for row, source_col, values in ((6, "B", [2.5, -3.5, 11]), (7, "C", [7, 1, 11])):
            for col, function, expected in zip("BCD", ("AVERAGE", "MIN", "MAX"), values):
                cell = self.cell(self.overview, f"{col}{row}")
                self.assertEqual(cell.findtext("s:f", namespaces=NS),
                                 f"{function}(Data!${source_col}$6:${source_col}$8)")
                self.assertAlmostEqual(float(cell.findtext("s:v", namespaces=NS)), expected)
        self.assertEqual(self.text_value(self.overview, "B5"), "Gjennomsnitt")
        self.assertIsNotNone(self.raw.find("s:autoFilter", NS))
        self.assertIsNotNone(self.raw.find(".//s:pane[@state='frozen']", NS))
        for sheet in (self.overview, self.raw):
            self.assertEqual(sheet.find("s:pageSetup", NS).get("paperSize"), "9")
        self.assertEqual(len(self.workbook.findall(".//s:definedName[@name='_xlnm.Print_Area']", NS)), 2)

    def test_each_column_chart_series_is_linked_to_editable_data(self):
        self.generate()
        chart = self.chart.find(".//c:barChart", NS)
        self.assertEqual(chart.find("c:barDir", NS).get("val"), "col")
        series = chart.findall("c:ser", NS)
        self.assertEqual(len(series), 2)
        for serie, column, values in zip(series, "BC", ([-3.5, 0, 11], [9, 11, 1])):
            self.assertEqual(serie.findtext("c:tx/c:strRef/c:f", namespaces=NS), f"Data!${column}$5")
            self.assertEqual(serie.findtext("c:cat/c:strRef/c:f", namespaces=NS), "Data!$A$6:$A$8")
            self.assertEqual(serie.findtext("c:val/c:numRef/c:f", namespaces=NS),
                             f"Data!${column}$6:${column}$8")
            saved = serie.findall("c:val/c:numRef/c:numCache/c:pt/c:v", NS)
            self.assertEqual([float(point.text) for point in saved], values)
        self.assertEqual(self.chart.findtext(".//c:valAx/c:title//c:f", namespaces=NS), "Data!$B$3")
        self.assertEqual(self.chart.findtext(".//c:catAx/c:title//c:f", namespaces=NS), "Data!$A$5")

    def test_english_single_observation(self):
        self.data.update(language="en", series=["Station"], rows=[["Site", 0]])
        self.generate()
        self.assertEqual(self.workbook.find(".//s:sheet", NS).get("name"), "Summary")
        self.assertEqual(self.text_value(self.overview, "B5"), "Mean")
        self.assertEqual(self.text_value(self.raw, "A3"), "Unit")
        self.assertEqual(self.cell(self.overview, "B6").findtext("s:v", namespaces=NS), "0")
        self.assertEqual(len(self.chart.findall(".//c:ser", NS)), 1)

    def test_translated_sheet_names_reach_formulas_chart_and_metadata(self):
        cases = [
            ("nn-NO", "Oversikt", "Data", "Kjelde", "Eining", "Gjennomsnitt"),
            ("fr-FR", "Synthèse", "Données", "Source\u00a0", "Unité", "Moyenne"),
            ("de-DE", "Übersicht", "Daten", "Quelle", "Einheit", "Mittelwert"),
            ("es-ES", "Resumen", "Datos", "Fuente", "Unidad", "Media"),
            ("pt-BR", "Resumo", "Dados", "Fonte", "Unidade", "Média"),
        ]
        for tag, summary, raw, source, unit, mean in cases:
            with self.subTest(tag=tag):
                self.data["language"] = tag
                self.generate()
                self.assertEqual(self.language, tag)
                self.assertEqual(self.chart.find("c:lang", NS).get("val"), tag)
                self.assertEqual([s.get("name") for s in self.workbook.findall(".//s:sheet", NS)], [summary, raw])
                self.assertEqual(self.text_value(self.raw, "A2"), source + ": " + self.data["source"])
                self.assertEqual(self.text_value(self.raw, "A3"), unit)
                self.assertEqual(self.text_value(self.overview, "B5"), mean)
                self.assertEqual(self.cell(self.raw, "B6").findtext("s:v", namespaces=NS), "-3.5")
                self.assertEqual(self.cell(self.overview, "B6").findtext("s:f", namespaces=NS),
                                 f"AVERAGE({raw}!$B$6:$B$8)")
                for formula in self.chart.findall(".//c:f", NS):
                    self.assertTrue(formula.text.startswith(raw + "!"), formula.text)

    def test_numeric_looking_category_labels_remain_linked_text(self):
        labels = ["001", "002", "1e3"]
        for row, label in zip(self.data["rows"], labels):
            row[0] = label
        self.generate()
        self.assertEqual([self.text_value(self.raw, f"A{row}") for row in range(6, 9)], labels)
        for series in self.chart.findall(".//c:ser", NS):
            self.assertIsNone(series.find("c:cat/c:numRef", NS))
            category = series.find("c:cat/c:strRef", NS)
            self.assertEqual(category.findtext("c:f", namespaces=NS), "Data!$A$6:$A$8")
            cache = category.findall("c:strCache/c:pt/c:v", NS)
            self.assertEqual([point.text for point in cache], labels)

    def test_counts_and_chart_preserve_blank_zero_and_empty_series(self):
        self.data.update(missing="blank", rows=[["A", 8, None], ["B", None, None],
                                                ["C", 13, None], ["D", 0, None]])
        self.generate()
        self.assertIsNone(self.cell(self.raw, "B7").find("s:v", NS))
        self.assertEqual(self.cell(self.raw, "B9").findtext("s:v", namespaces=NS), "0")
        for address, expected in (("B6", "7"), ("C6", "0"), ("D6", "13"), ("E6", "3"), ("E7", "0")):
            self.assertEqual(self.cell(self.overview, address).findtext("s:v", namespaces=NS), expected)
        for col in "BCD":
            cell = self.cell(self.overview, col + "7")
            self.assertFalse(cell.findtext("s:v", namespaces=NS))
            self.assertTrue(cell.findtext("s:f", namespaces=NS).startswith("IF(COUNT("))
        points = self.chart.findall(".//c:ser[1]/c:val/c:numRef/c:numCache/c:pt", NS)
        self.assertEqual([p.get("idx") for p in points], ["0", "2", "3"])
