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
