"""Exercise local reference checks with structured metadata and citation keys."""

from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch


SKILL = Path(__file__).resolve().parents[1] / "skills/academic-skill"
with patch.object(sys, "path", [str(SKILL / "scripts"), *sys.path]):
    import sjekk_referanser as citations


class ReferenceList(unittest.TestCase):
    def test_comparison_normalizes_resolver_urls_and_keeps_the_original(self):
        items = [
            {"id": "A", "DOI": "doi: 10.0000/Example(S1)"},
            {"id": "B", "DOI": "HTTPS://doi.org/10.0000/example%28s1%29?x=1#heading"},
            {"id": "C", "DOI": "http://dx.doi.org/10.0000/EXAMPLE(s1)"},
            {"id": "D", "DOI": "10.0000/example(s1)."},
        ]
        original = deepcopy(items)
        self.assertEqual(citations.audit(items)["review"], ["Repeated DOI in entries 1, 2, 3"])
        self.assertEqual(items, original)

    def test_missing_doi_is_permitted_and_bad_doi_is_for_review(self):
        items = [{"id": "A"}, {"id": "a", "DOI": "https://example.org/10.0000/book"}]
        self.assertEqual(citations.audit(items)["review"], ["Reference 2: check DOI format"])
        self.assertEqual(citations.audit(items[:1])["review"], [])

    def test_duplicate_ids_are_visible_even_with_distinct_metadata(self):
        items = [{"id": 1}, {"id": "1", "title": "Other entry"}, {"id": "01"}]
        self.assertEqual(citations.audit(items), {
            "entries": 3, "unique_ids": 2, "review": ["Repeated ID in entries 1, 2"],
        })

    def test_bad_ids_and_shapes_cannot_pass_an_audit(self):
        for raw in ({}, [None], [{}], [{"id": True}], [{"id": " A"}], [{"id": []}], [{"id": ""}]):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                citations.audit(raw)
        self.assertTrue(citations.audit([])["review"])
