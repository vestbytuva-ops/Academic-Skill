"""Exercise local reference checks with structured metadata and citation keys."""

from copy import deepcopy
import json
from pathlib import Path
import shutil
import subprocess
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


def cite(*keys):
    return {"t": "Cite", "c": [[{"citationId": key} for key in keys], []]}


class DocumentComparison(unittest.TestCase):
    def setUp(self):
        self.items = [{"id": "A"}, {"id": "B"}, {"id": "C"}]
        self.doc = {
            "pandoc-api-version": [1, 23, 1],
            "meta": {},
            "blocks": [{"t": "Para", "c": [cite("A", "B"), cite("A")]}],
        }

    def test_groups_footnotes_and_metadata(self):
        self.doc["blocks"].append({"t": "Note", "c": [{"t": "Para", "c": [cite("C")]}]})
        self.doc["meta"]["abstract"] = {"t": "MetaInlines", "c": [cite("B")]}
        result = citations.audit(self.items, self.doc)
        self.assertEqual(result["review"], [])
        self.assertEqual(result["citation_count"], 5)
        self.assertEqual(result["cited_ids"], 3)

    def test_does_not_parse_emails_or_code_as_citations(self):
        self.doc["blocks"].append({"t": "Para", "c": [
            {"t": "Str", "c": "mail@example.org"}, {"t": "Code", "c": [["", [], []], "@C"]},
        ]})
        result = citations.audit(self.items, self.doc)
        self.assertEqual(result["unused"], ["C"])
        self.assertEqual(result["missing"], {})

    def test_case_sensitive_missing_keys_include_where_to_look(self):
        self.doc["blocks"].append(cite("a", "d"))
        self.doc["meta"]["abstract"] = cite("a")
        result = citations.audit(self.items, self.doc)
        self.assertEqual(result["missing"], {"a": ["meta.abstract", "block 2"], "d": ["block 2"]})
        self.assertEqual(result["unused"], ["C"])
        self.assertEqual(len(result["review"]), 2)

    def test_nocite_works_for_individual_keys_and_wildcard(self):
        for key in ("C", "*"):
            self.doc["meta"]["nocite"] = {"t": "MetaInlines", "c": [cite(key)]}
            result = citations.audit(self.items, self.doc)
            self.assertEqual(result["review"], [])
            self.assertEqual(result["citation_count"], 3)
            self.assertEqual(result["nocite"], [key])
        self.doc["meta"]["nocite"] = cite("*", "unknown")
        self.doc["blocks"].append(cite("absent"))
        self.assertEqual(citations.audit(self.items, self.doc)["missing"],
                         {"absent": ["block 2"], "unknown": ["meta.nocite"]})

    def test_zero_citations_are_not_certified_by_a_wildcard(self):
        self.doc.update(blocks=[], meta={"nocite": cite("*")})
        self.assertIn("No citation nodes", citations.audit(self.items, self.doc)["review"][0])

    def test_malformed_documents_and_embedded_bibliographies_fail_explicitly(self):
        for doc in ({}, [], {"meta": {}, "blocks": []}, dict(self.doc, meta={"references": {}}),
                    dict(self.doc, blocks=[cite()]), dict(self.doc, blocks=[cite(None)])):
            with self.subTest(doc=doc), self.assertRaises(ValueError):
                citations.audit(self.items, doc)

    @unittest.skipUnless(shutil.which("pandoc"), "Pandoc is optional")
    def test_latex_project_and_bibliography_with_real_pandoc(self):
        working = SKILL / "assets/latex"

        def convert(name, reader, writer):
            return json.loads(subprocess.check_output(
                ["pandoc", "--from", reader, "--to", writer, "--fail-if-warnings", name], cwd=working,
            ))

        doc = convert("manuskript.tex", "latex", "json")
        items = convert("kilder.bib", "bibtex", "csljson")
        result = citations.audit(items, doc)
        self.assertEqual(result["review"], [])
        self.assertEqual(result["citation_count"], 1)
        self.assertEqual(items[0]["id"], "lesesal2026")
