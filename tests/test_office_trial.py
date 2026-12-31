"""Exercise the offline file probe with genuine OOXML books and documents."""
import importlib.util
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from tools import office_trial as trial


class OfficeProbe(unittest.TestCase):
    def setUp(self):
        scratch = TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.folder = Path(scratch.name)
        self.xlsx, self.docx = (self.folder / n for n in trial.NAMES)

    def test_missing_invalid_and_unsafe_packages_do_not_count_as_deliveries(self):
        for data in (None, b"nope", b"<!DOCTYPE t><t/>"):
            if data and data.startswith(b"<"):
                with ZipFile(self.xlsx, "w") as z:
                    z.writestr("xl/workbook.xml", data)
            elif data:
                self.xlsx.write_bytes(data)
            for file in trial.inspect(self.folder).values():
                self.assertFalse(file["checks"]["readable"])

    @unittest.skipUnless(importlib.util.find_spec("xlsxwriter"), "requires XlsxWriter")
    def test_live_chart_formula_and_blank_are_independent(self):
        import xlsxwriter
        for blank, cache, chart, expected in (
            (None, 7, "B2:B5", []), (0, 7, "B2:B5", ["measurements"]),
            (None, 0, "B2:B5", ["average_cache"]), (None, 7, "B2:B4", ["linked_chart"]),
        ):
            with xlsxwriter.Workbook(self.xlsx) as book:
                sheet = book.add_worksheet("Lab data")
                sheet.write_column("A2", list("ABCD"))
                sheet.write_column("B2", [8, blank, 13, 0])
                sheet.write_formula("B6", "=AVERAGE($B$2:$B$5)", None, cache)
                sheet.write_formula("B7", "=COUNT(B2:B5)", None, 3)
                native = book.add_chart({"type": "column"})
                native.add_series({"values": "='Lab data'!" + chart})
                sheet.insert_chart("D1", native)
            file = trial.inspect(self.folder)[trial.NAMES[0]]
            self.assertEqual(len(file["sha256"]), 64)
            self.assertEqual([k for k, ok in file["checks"].items() if not ok], expected)

    @unittest.skipUnless(importlib.util.find_spec("xlsxwriter"), "requires XlsxWriter")
    def test_only_matching_nonempty_range_guards_are_equivalent(self):
        import xlsxwriter
        for formula, expected in (
            ('=IF(COUNT(B2:B5),AVERAGE(B2:B5),"")', True),
            ('=IF(COUNT(B2:B5)>0,AVERAGE($B$2:$B$5),"")', True),
            ('=IF(COUNT(B2:B4),AVERAGE(B2:B5),"")', False),
            ('=IF(0,AVERAGE(B2:B5),7)', False),
            ('=AVERAGE(B2:B5)+1', False),
        ):
            with xlsxwriter.Workbook(self.xlsx) as book:
                sheet = book.add_worksheet()
                sheet.write_column("B2", [8, None, 13, 0])
                sheet.write_formula("B7", formula, None, 7)
            probe = trial.inspect(self.folder)[trial.NAMES[0]]
            self.assertEqual(probe["checks"]["measurements"], expected)

    @unittest.skipUnless(importlib.util.find_spec("docx"), "requires python-docx")
    def test_real_word_body_is_read_but_semantics_are_left_for_review(self):
        from docx import Document
        for line, passed in (("", False), ("37 and 13", False), ("Mean 7 minutes (n = 3).", True)):
            doc = Document()
            doc.add_paragraph(line)
            doc.save(self.docx)
            result = trial.inspect(self.folder)[trial.NAMES[1]]["checks"]
            self.assertEqual(result["observed_summary_numbers"], passed)
