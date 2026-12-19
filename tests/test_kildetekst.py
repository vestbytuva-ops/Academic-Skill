"""Check physical source pages without inferring literary or scientific meaning."""

import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/academic-skill/scripts"
with patch.object(sys, "path", [str(SCRIPTS), *sys.path]):
    import kildetekst as sources


class LocalFiles(unittest.TestCase):
    def test_explicit_mapping_preserves_bom_text_lines_and_empty_pages(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "øving.MD"
            content = "Kapittel\r\nÆøå\f\fEtterord"
            path.write_bytes(content.encode("utf-8-sig"))
            pages = sources.load_sources([("A1", str(path))], {"A1"})
            self.assertEqual(pages, {"A1": ("Kapittel\nÆøå", "", "Etterord")})
            self.assertEqual(path.read_bytes(), content.encode("utf-8-sig"))

    def test_reject_conflicting_or_unknown_keys_before_reading(self):
        for key in ("A", "B", "", "../other"):
            with self.subTest(key=key), patch.object(sources, "read_pages") as reader:
                with self.assertRaises(ValueError):
                    sources.load_sources([("A", "one.txt"), (key, "two.txt")], {"A"})
                reader.assert_not_called()

    def test_no_implicit_conversion_of_unknown_or_binary_files(self):
        with TemporaryDirectory() as directory:
            for name, content in (("z.doc", b"test"), ("z.txt", b"a\x00"), ("z.txt", b"\xff\xfc")):
                path = Path(directory) / name
                path.write_bytes(content)
                with self.subTest(name=name), self.assertRaises(ValueError):
                    sources.read_pages(path)


class PdfSource(unittest.TestCase):
    def test_extract_real_pdf_without_shifting_blank_pages(self):
        from reportlab.pdfgen.canvas import Canvas

        with TemporaryDirectory() as directory:
            path = Path(directory) / "trial.pdf"
            pdf = Canvas(str(path), invariant=1)
            pdf.drawString(72, 720, "Appendix A")
            pdf.showPage()
            pdf.showPage()
            pdf.drawString(72, 720, "9 av 14 svarte på undersøkelsen.")
            pdf.save()
            raw = path.read_bytes()
            pages = sources.read_pages(path)
            self.assertEqual(len(pages), 3)
            self.assertFalse(pages[1].strip())
            self.assertIn("9 av 14 svarte på undersøkelsen.", pages[2])
            self.assertEqual(path.read_bytes(), raw)

    def test_no_bypass_for_protected_or_empty_files(self):
        from pypdf import PdfWriter

        with TemporaryDirectory() as directory:
            path = Path(directory) / "unreadable.pdf"
            writer = PdfWriter()
            writer.write(str(path))
            with self.assertRaisesRegex(ValueError, "no pages"):
                sources.read_pages(path)
            writer.add_blank_page(width=100, height=100)
            writer.encrypt("example")
            writer.write(str(path))
            with self.assertRaisesRegex(ValueError, "Encrypted"):
                sources.read_pages(path)

    def test_pdf_dependency_is_optional_and_has_a_text_fallback(self):
        with patch.dict(sys.modules, {"pypdf": None}):
            with self.assertRaisesRegex(ValueError, "UTF-8 text export"):
                sources.read_pages(Path("paper.pdf"))
