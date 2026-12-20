"""Test citation preparation and local Pandoc output on fictional examples."""

import json
import sys
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

SKILL = Path(__file__).resolve().parents[1] / "skills/academic-skill"
with patch.object(sys, "path", [str(SKILL / "scripts"), *sys.path]):
    import stildata as data


class RenderData(unittest.TestCase):
    def test_only_explicit_metadata_survives_and_the_original_is_untouched(self):
        entry = {
            "id": "private", "type": "article-journal", "title": "Reading", "abstract": "private",
            "note": "private", "file": "/private", "article-number": "e14",
            "author": [{"family": "Berg", "given": "Anne", "address": "private"}],
            "issued": {"date-parts": [[2021]], "note": "private"},
            "DOI": "https://doi.org/10.0000/A%28B%29?user=private#fragment",
            "URL": "https://example.org/paper?utm_source=chatgpt.com&edition=2#page=3",
        }
        before = deepcopy(entry)
        cleaned = data.bibliographic_item(entry, "item1")
        self.assertEqual(cleaned["DOI"], "10.0000/A(B)")
        self.assertEqual(cleaned["URL"], "https://example.org/paper?edition=2#page=3")
        self.assertEqual(cleaned["number"], "e14")
        self.assertNotIn("private", json.dumps(cleaned))
        self.assertEqual(before, entry)

    def test_no_file_links_or_ambiguous_doi_paths(self):
        for value in ("file:///private", "https://name:password@example.org", "bad", "http://[", " https://x"):
            self.assertIsNone(data.web_link(value))
        for value in ("bad", "10.0000/x?private", "10.0000/a#b", "10.0000/../x", 12):
            self.assertIsNone(data.bare_doi(value))
        self.assertEqual(data.bare_doi("doi: 10.0000/Test"), "10.0000/Test")
        with self.assertRaises(ValueError):
            data.bibliographic_item({"translator": ["A"]}, "item")
