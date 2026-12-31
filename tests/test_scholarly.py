"""Offline checks for the same request shapes as the optional public metadata search."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/academic-skill/scripts"
with patch.object(sys, "path", [str(SCRIPTS), *sys.path]):
    import scholarly_index as index


def request(provider="crossref", **extra):
    return {"id": "Q1", "provider": provider, "query": "læring & feedback", **extra}


class Requests(unittest.TestCase):
    def test_request_has_only_public_fields_and_real_filter_syntax(self):
        plan = index.prepare(request(pages=3, page_size=4, targets=["Secret"], **{
            "from": "2014-01-01", "until": "2021-12-31"}))
        url = index.endpoint(plan, 3)
        self.assertNotIn("Secret", url)
        self.assertTrue(url.startswith(index.CROSSREF + "?"))
        params = parse_qs(urlsplit(url).query)
        self.assertEqual(params["offset"], ["8"])
        self.assertEqual(params["sort"], ["score"])
        self.assertEqual(params["query.bibliographic"], ["læring & feedback"])
        self.assertEqual(params["filter"], ["from-pub-date:2014-01-01,until-pub-date:2021-12-31"])
        del plan["field"]
        plan["provider"] = "europepmc"
        url = index.endpoint(plan, 2, cursor="a+b&x=1")
        params = parse_qs(urlsplit(url).query)
        self.assertEqual(params["cursorMark"], ["a+b&x=1"])
        self.assertEqual(params["query"], ["(læring & feedback) AND FIRST_PDATE:[2014-01-01 TO 2021-12-31]"])
        self.assertNotIn("x", params)

    def test_bibliography_and_citing_records_have_distinct_fixed_routes(self):
        for purpose, route in (("forward", "citations"), ("backward", "references")):
            plan = {"id": "Q2", "provider": "europepmc", "seed": "S1", "purpose": purpose,
                    "record": "MED:24760141", "pages": 2}
            url = index.endpoint(plan, 2)
            self.assertTrue(url.startswith(index.EPMC + "MED/24760141/" + route + "?"))
            self.assertEqual(parse_qs(urlsplit(url).query)["page"], ["2"])
            for overrides in ({"record": "../other"}, {"query": "secret"}, {"provider": "crossref"}):
                with self.assertRaises(ValueError):
                    index.endpoint({**plan, **overrides})

    def test_ambiguous_or_excessive_plans_fail_before_transport(self):
        for overrides in ({"pages": True}, {"pages": 5}, {"page_size": 0}, {"page_size": 21},
                          {"provider": "arbitrary"}, {"url": "other"}, {"until": "2021-02-29"},
                          {"targets": ["x", "x"]}, {"field": "url"}, {"query": "a@example.org"},
                          {"query": "https://example.org"}, {"query": "token=secret"},
                          {"query": "C:\\Users\\file"}, {"query": "name\nother"}, {"query": "12345678901"}):
            with self.subTest(values=overrides), self.assertRaises(ValueError):
                index.endpoint(request(**overrides))
        with self.assertRaises(ValueError):
            index.endpoint(request(), page=2)

def cross_response(rows, hits=None):
    return {"status": "ok", "message": {"total-results": len(rows) if hits is None else hits, "items": rows}}


class IndexPages(unittest.TestCase):
    def test_crossref_marks_versions_and_update_direction_without_importing_abstracts(self):
        payload = cross_response([{
            "DOI": "10.1234/ABC", "title": ["A title"], "abstract": "Do not import this abstract",
            "relation": {"is-preprint-of": [{"id-type": "doi", "id": "10.1234/Article"}]},
            "update-to": [{"DOI": "10.1234/Previous", "type": "correction", "source": "publisher"}],
        }])
        page, cursor = index.parse_page(index.prepare(request()), payload)
        self.assertIsNone(cursor)
        record = page["records"][0]
        self.assertEqual(record["doi"], "10.1234/abc")
        self.assertEqual(record["relations"], [
            {"kind": "is-preprint-of", "doi": "10.1234/article"},
            {"direction": "updates", "kind": "correction", "doi": "10.1234/previous"},
        ])
        self.assertNotIn("abstract", str(page))

    def test_unmatched_references_and_unidentifiable_rows_are_visible_in_coverage(self):
        plan = {"provider": "europepmc", "purpose": "backward", "page_size": 3}
        data = {"hitCount": 41, "referenceList": {"reference": [
            {"doi": "10.1234/ABC", "match": "N"}, {"source": "MED", "id": "23"},
            {"title": "No identifier", "authorString": "Sensitive field"}]}}
        page, _ = index.parse_page(plan, data)
        self.assertEqual((page["hits"], page["returned"], len(page["records"])), (41, 3, 2))
        self.assertNotIn("title", page["records"][0])
        self.assertEqual(page["records"][1]["europepmc"], "MED:23")
        self.assertNotIn("Sensitive", str(page))

    def test_no_results_distinguished_from_an_unusable_response(self):
        plan = index.prepare(request("europepmc"))
        self.assertEqual(index.parse_page(plan, {"hitCount": 0})[0]["records"], [])
        for response in ({}, {"hitCount": False}, {"hitCount": 1}, {"hitCount": -1},
                         {"hitCount": 0, "nextCursorMark": []},
                         {"hitCount": 0, "resultList": {"result": [{"id": 1}]}}):
            with self.assertRaises(ValueError):
                index.parse_page(plan, response)
        with self.assertRaises(ValueError):
            index.parse_page(index.prepare(request()), {"status": "error", "message": "private"})
