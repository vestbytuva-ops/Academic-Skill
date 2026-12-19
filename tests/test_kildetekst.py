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
