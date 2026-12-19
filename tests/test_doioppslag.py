"""Test the network boundary with synthetic responses only."""

import sys
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlsplit

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/academic-skill/scripts"
with patch.object(sys, "path", [str(SCRIPTS), *sys.path]):
    import doioppslag as lookup
    from sjekk_referanser import doi_key


class Requests(unittest.TestCase):
    def test_select_only_the_registry_and_doi_path(self):
        key = doi_key("https://dx.doi.org/10.0000/ABC%28x%29?token=private#page=3")
        for provider, host in (("crossref", "api.crossref.org"), ("openalex", "api.openalex.org")):
            request = lookup.request_for(provider, key)
            url = urlsplit(request.full_url)
            self.assertEqual((url.scheme, url.hostname, url.query, url.fragment), ("https", host, "", ""))
            self.assertTrue(url.path.endswith("/10.0000/abc%28x%29"))
            self.assertEqual(request.get_method(), "GET")
            self.assertIsNone(request.data)
            self.assertEqual(set(request.headers), {"Accept", "User-agent"})

    def test_reserved_paths_and_ambiguous_query_fields_are_not_sent(self):
        for raw in ("", "10.0000/abc?secret", "10.0000/abc#secret", "10.0000/%2e%2e/a",
                    "10.0000/../other", "10.0000/./abc", "10.0000/a\\b", "10.0000/a b",
                    "10.0000/abc\x00", "10.0000//abc", "https://example.org/10.0000/test"):
            with self.subTest(raw=raw):
                self.assertIsNone(lookup.request_for("crossref", raw))
        for raw in ("https://doi.org/10.0000/a%00", "https://doi.org/10.0000/a%FF", "10.0000/a\nb"):
            self.assertIsNone(doi_key(raw))
        with self.assertRaises(ValueError):
            lookup.request_for("unselected", "10.0000/example")
        self.assertIsNone(lookup.NoRedirect().redirect_request(None, None, 302, "", {}, "https://example.org/"))
