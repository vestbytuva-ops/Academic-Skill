"""Check table boundaries and formula-like text with the standard library."""

import csv
import io
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

SKILL = Path(__file__).resolve().parents[1] / "skills/academic-skill"
with patch.object(sys, "path", [str(SKILL / "scripts"), *sys.path]):
    import utvalgstabell as table


class Tables(unittest.TestCase):
    def test_text_formulas_are_inert_even_with_leading_spaces_or_fullwidth_operators(self):
        for value in ("=1+1", "\t12", "\rA", " \u200b +123", "   @user", "－1", "＝2+2", "-3"):
            self.assertTrue(table.plain_cell(value).startswith("'"))
        for value in ("", "0", "Åse", "p. 38–39", "Field = value", "O'Brien"):
            self.assertEqual(table.plain_cell(value), value)
        for bad in (None, 4, "\x00secret"):
            with self.assertRaises(ValueError):
                table.plain_cell(bad)

    def test_both_delimiters_keep_quotes_newlines_and_norwegian_text_inside_one_record(self):
        row = {"id": "A.3", "title": 'Øving, steg 1; "Nytt"\n=2', "note": "=2+2"}
        for name, symbol in (("comma", ","), ("semicolon", ";")):
            raw = table.csv_bytes(tuple(row), [row], name)
            self.assertTrue(raw.startswith(b"\xef\xbb\xbf"))
            parsed = csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline=""), delimiter=symbol)
            self.assertEqual(list(parsed), [dict(row, note="'=2+2")])
        with self.assertRaises(ValueError):
            table.csv_bytes(("id", "title"), [row])
