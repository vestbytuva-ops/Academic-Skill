import json
from pathlib import Path
import sys
import tempfile
import unittest

from pypdf import PdfReader

SKILL = Path(__file__).resolve().parents[1] / "skills/academic-skill"
sys.path.insert(0, str(SKILL / "scripts"))
from rapport_pdf import write_pdf


class PrintableReportTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((SKILL / "assets/rapport-eksempel.json").read_text(encoding="utf-8"))

    def test_pdf_language_captions_footer_and_numbers_match_each_other(self):
        cases = [
            ("nn", "nn-NO", "Kjelde", "Eining", "Side"),
            ("fr", "fr-FR", "Source ", "Unité ", "Page"),
            ("de", "de-DE", "Quelle", "Einheit", "Seite"),
            ("es", "es-ES", "Fuente", "Unidad", "Página"),
            ("pt-BR", "pt-BR", "Fonte", "Unidade", "Página"),
            ("en-GB", "en-GB", "Source", "Unit", "Page"),
        ]
        for code, tag, source, unit, page in cases:
            with self.subTest(code=code), tempfile.TemporaryDirectory() as tmp:
                pdf = Path(tmp) / "report.pdf"
                write_pdf(pdf, {**self.data, "language": code, "source": "A1", "unit": "kg",
                                "rows": [["1.0", -3.25, 1]]})
                reader = PdfReader(pdf)
                self.assertEqual(reader.trailer["/Root"]["/Lang"], tag)
                text = reader.pages[0].extract_text().replace("\u00a0", " ")
                for expected in (source + ": A1", unit + ": kg", page + " 1", "1.0"):
                    self.assertIn(expected, text)
                self.assertEqual(text.count("-3.25" if code == "en-GB" else "-3,25"), 2)

    def test_long_table_repeats_headings_and_retains_negative_and_zero_values(self):
        data = {**self.data, "series": ["Before", "After"], "category": "Observation", "language": "en",
                "rows": [[f"Row {i:03}", -1.25, 0] for i in range(100)]}
        with tempfile.TemporaryDirectory() as tmp:
            pdf = Path(tmp) / "table.pdf"
            write_pdf(pdf, data)
            pages = [page.extract_text() for page in PdfReader(pdf).pages]
        self.assertGreater(len(pages), 1)
        for index, text in enumerate(pages, 1):
            for expected in ("Observation", "Before", "After", f"Page {index}"):
                self.assertIn(expected, text)
        full = "\n".join(pages)
        self.assertEqual(full.count("-1.25"), 100)
        for label, *_ in data["rows"]:
            self.assertEqual(full.count(label), 1)

    def test_short_chart_is_vector_art_and_norwegian_text_is_searchable(self):
        data = {**self.data, "title": "Måling av frø & grønt", "rows": [["Øst", 0, -1.5], ["Vest", 2, 3]]}
        with tempfile.TemporaryDirectory() as tmp:
            pdf = Path(tmp) / "example.pdf"
            write_pdf(pdf, data)
            page, = PdfReader(pdf).pages
            text = page.extract_text()
            self.assertFalse(list(page.images))
            self.assertGreaterEqual(page.get_contents().get_data().count(b" re"), 4)
        for expected in (data["title"], data["source"], "Øst", "Vest", "-1,5"):
            self.assertIn(expected, text)

    def test_printed_summary_counts_zero_and_omits_unknown_cells(self):
        data = {**self.data, "missing": "blank", "series": ["Time", "Lost"], "language": "en",
                "unit": "min", "rows": [["A", 8, None], ["B", None, None], ["C", 13, None], ["D", 0, None]]}
        with tempfile.TemporaryDirectory() as tmp:
            pdf = Path(tmp) / "example.pdf"
            write_pdf(pdf, data)
            text = PdfReader(pdf).pages[0].extract_text()
            self.assertIn("Mean = 7 min (n = 3)", text)
            self.assertIn("(n = 0)", text)
            self.assertNotIn("None", text)
