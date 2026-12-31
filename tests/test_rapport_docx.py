"""Check the Word drawing, its chart caches and its internal workbook as a reader would."""

from importlib import util
from io import BytesIO
from pathlib import Path
import posixpath
import sys
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET
from zipfile import ZipFile


SCRIPTS = Path(__file__).resolve().parents[1] / "skills" / "academic-skill" / "scripts"
OFFICE = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
NS = {
    "w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main",
    "wp": "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing",
    "c": "http://schemas.openxmlformats.org/drawingml/2006/chart",
    "s": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
    "rel": "http://schemas.openxmlformats.org/package/2006/relationships",
    "ct": "http://schemas.openxmlformats.org/package/2006/content-types",
}
DATA = {
    "title": "Samples by region", "summary": "Measurements are grouped by site.",
    "unit": "kg", "source": "Sample log, page 2", "category": "Region",
    "series": ["=A1", "B & C"], "rows": [["001", -3, 0], ["002", 4.75, 12]],
    "language": "en",
}


def internal_part(package, part, reference, kind):
    folder, name = posixpath.split(part)
    rels = ET.fromstring(package.read(posixpath.join(folder, "_rels", name + ".rels")))
    relationship = rels.find(f"rel:Relationship[@Id='{reference}']", NS)
    if relationship is None or relationship.get("Type") != OFFICE + "/" + kind:
        raise AssertionError(f"Missing {kind} relationship {reference} from {part}")
    if relationship.get("TargetMode", "Internal") != "Internal":
        raise AssertionError(f"External dependency in {part}")
    return posixpath.normpath(posixpath.join(folder, relationship.attrib["Target"]))


@unittest.skipUnless(util.find_spec("docx") and util.find_spec("xlsxwriter"),
                     "Word reports require python-docx and XlsxWriter")
class WordReportTests(unittest.TestCase):
    def render(self, data):
        spec = util.spec_from_file_location("rapport_docx", SCRIPTS / "rapport_docx.py")
        module = util.module_from_spec(spec)
        with patch.object(sys, "path", [str(SCRIPTS), *sys.path]):
            spec.loader.exec_module(module)
        buffer = BytesIO()
        module.write_docx(buffer, data)
        return buffer

    def test_localised_table_chart_and_embedded_workbook_remain_consistent(self):
        cases = [
            ("nb", "nb-NO", "Data", "Kilde", "Enhet"),
            ("nn", "nn-NO", "Data", "Kjelde", "Eining"),
            ("fr", "fr-FR", "Données", "Source\u00a0", "Unité\u00a0"),
            ("de", "de-DE", "Daten", "Quelle", "Einheit"),
            ("es", "es-ES", "Datos", "Fuente", "Unidad"),
            ("pt-BR", "pt-BR", "Dados", "Fonte", "Unidade"),
            ("en-GB", "en-GB", "Data", "Source", "Unit"),
        ]
        for code, tag, sheet, source, unit in cases:
            with self.subTest(code=code), ZipFile(self.render({**DATA, "language": code})) as package:
                core = ET.fromstring(package.read("docProps/core.xml"))
                self.assertEqual(core.findtext("{http://purl.org/dc/elements/1.1/}language"), tag)
                styles = ET.fromstring(package.read("word/styles.xml"))
                self.assertEqual(styles.find(".//w:docDefaults//w:lang", NS).get(f'{{{NS["w"]}}}val'), tag)
                doc = ET.fromstring(package.read("word/document.xml"))
                texts = [element.text for element in doc.findall(".//w:t", NS)]
                self.assertIn(source + ": " + DATA["source"], texts)
                self.assertIn(unit + ": kg", texts)
                self.assertIn("4.75" if code == "en-GB" else "4,75", texts)
                chart = ET.fromstring(package.read("word/charts/chart1.xml"))
                self.assertEqual(chart.find("c:lang", NS).get("val"), tag)
                self.assertEqual(chart.findtext(".//c:cat/c:strRef/c:f", namespaces=NS), sheet + "!$A$2:$A$3")
                reference = chart.find("c:externalData", NS)
                self.assertIsNotNone(reference)
                embedded_id = reference.attrib[f"{{{OFFICE}}}id"]
                target = internal_part(package, "word/charts/chart1.xml", embedded_id, "package")
                with ZipFile(BytesIO(package.read(target))) as workbook:
                    workbook_xml = ET.fromstring(workbook.read("xl/workbook.xml"))
                    self.assertEqual(workbook_xml.find(".//s:sheet", NS).get("name"), sheet)
                    embedded = ET.fromstring(workbook.read("xl/charts/chart1.xml"))
                    self.assertEqual(embedded.find("c:lang", NS).get("val"), tag)
                    self.assertEqual([p.text for p in embedded.findall(".//c:cat//c:v", NS)][:2], ["001", "002"])
                    self.assertEqual([p.text for p in embedded.findall(".//c:val//c:v", NS)][:2], ["-3", "4.75"])

    def test_document_chart_and_workbook_share_labels_ranges_and_values(self):
        buffer = self.render(DATA)
        with ZipFile(buffer) as package:
            self.assertIsNone(package.testzip())
            doc_name = "word/document.xml"
            doc = ET.fromstring(package.read(doc_name))
            texts = [el.text for el in doc.findall(".//w:t", NS)]
            self.assertIn(DATA["title"], texts)
            self.assertIn("Source: " + DATA["source"], texts)
            self.assertIn("Unit: " + DATA["unit"], texts)
            table = doc.find(".//w:tbl", NS)
            self.assertIsNotNone(table.find("w:tr/w:trPr/w:tblHeader", NS))
            self.assertEqual(
                [[el.text for el in row.findall("w:tc/w:p/w:r/w:t", NS)]
                 for row in table.findall("w:tr", NS)],
                [["Region", "=A1", "B & C"], ["001", "-3", "0"], ["002", "4.75", "12"]],
            )
            drawing = doc.find(".//wp:inline//c:chart", NS)
            chart_name = internal_part(package, doc_name, drawing.attrib[f"{{{OFFICE}}}id"], "chart")
            chart = ET.fromstring(package.read(chart_name))
            for axis in ("catAx", "valAx"):
                self.assertEqual(chart.find(f".//c:{axis}/c:delete", NS).get("val"), "0")
            self.assertEqual(chart.find(".//c:legend/c:overlay", NS).get("val"), "0")
            types = ET.fromstring(package.read("[Content_Types].xml"))
            chart_type = types.find(f"ct:Override[@PartName='/{chart_name}']", NS)
            self.assertTrue(chart_type.get("ContentType").endswith("drawingml.chart+xml"))
            embedded_id = chart.find("c:externalData", NS).attrib[f"{{{OFFICE}}}id"]
            xlsx_name = internal_part(package, chart_name, embedded_id, "package")
            workbook_bytes = package.read(xlsx_name)

        with ZipFile(BytesIO(workbook_bytes)) as workbook:
            self.assertIsNone(workbook.testzip())
            book = ET.fromstring(workbook.read("xl/workbook.xml"))
            data_sheet = book.find(".//s:sheet[@name='Data']", NS)
            sheet_id = data_sheet.attrib[f"{{{OFFICE}}}id"]
            sheet_name = internal_part(workbook, "xl/workbook.xml", sheet_id, "worksheet")
            sheet = ET.fromstring(workbook.read(sheet_name))
            self.assertIsNone(sheet.find(".//s:f", NS), "A text label became an Excel formula")
            strings = [el.text for el in ET.fromstring(workbook.read("xl/sharedStrings.xml"))
                       .findall("s:si/s:t", NS)]
            cells = {}
            for cell in sheet.findall(".//s:c", NS):
                value = cell.findtext("s:v", namespaces=NS)
                cells[cell.attrib["r"]] = strings[int(value)] if cell.get("t") == "s" else float(value)

        series = chart.findall(".//c:barChart/c:ser", NS)
        self.assertEqual(len(series), 2)
        for index, (entry, column) in enumerate(zip(series, ("B", "C"))):
            name = entry.find("c:tx/c:strRef", NS)
            self.assertEqual(name.findtext("c:f", namespaces=NS), f"Data!${column}$1")
            self.assertEqual(name.findtext(".//c:v", namespaces=NS), cells[column + "1"])
            self.assertEqual(cells[column + "1"], DATA["series"][index])
            categories = entry.find("c:cat/c:strRef", NS)
            self.assertEqual(categories.findtext("c:f", namespaces=NS), "Data!$A$2:$A$3")
            self.assertEqual([el.text for el in categories.findall(".//c:pt/c:v", NS)], ["001", "002"])
            self.assertEqual([cells["A2"], cells["A3"]], ["001", "002"])
            values = entry.find("c:val/c:numRef", NS)
            self.assertEqual(values.findtext("c:f", namespaces=NS), f"Data!${column}$2:${column}$3")
            cache = [float(el.text) for el in values.findall(".//c:pt/c:v", NS)]
            self.assertEqual(cache, [cells[column + "2"], cells[column + "3"]])
            self.assertEqual(cache, [row[index + 1] for row in DATA["rows"]])

    def test_missing_time_stays_blank_in_word_table_and_embedded_chart(self):
        data = {**DATA, "missing": "blank", "series": ["Time"], "unit": "min",
                "rows": [["A", 8], ["B", None], ["C", 13], ["D", 0]]}
        with ZipFile(self.render(data)) as package:
            doc = ET.fromstring(package.read("word/document.xml"))
            self.assertIn("Time: Mean = 7 min (n = 3)", "".join(doc.itertext()))
            rows = doc.findall(".//w:tbl/w:tr", NS)
            self.assertEqual("".join(rows[2].findall("w:tc", NS)[1].itertext()), "")
            self.assertEqual("".join(rows[4].findall("w:tc", NS)[1].itertext()), "0")
            chart = ET.fromstring(package.read("word/charts/chart1.xml"))
            self.assertEqual([p.get("idx") for p in chart.findall(".//c:val//c:pt", NS)], ["0", "2", "3"])
