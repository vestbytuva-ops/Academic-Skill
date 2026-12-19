"""Test the network boundary with synthetic responses only."""

import io
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError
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


class RegistryResponses(unittest.TestCase):
    def reply(self, data):
        response = io.BytesIO(data)
        response.status = 200
        with patch.object(lookup, "build_opener") as opener:
            opener.return_value.open.return_value = response
            result = lookup.lookup("crossref", "10.0000/trial")
            args, kwargs = opener.return_value.open.call_args
            self.assertEqual(kwargs, {"timeout": lookup.TIMEOUT})
            self.assertEqual(args[0].full_url, "https://api.crossref.org/works/10.0000/trial")
            self.assertTrue(response.closed)
            return result

    def test_response_must_match_the_requested_doi(self):
        self.assertEqual(self.reply(b'{"DOI":"10.0000/TRIAL"}').doi, "10.0000/trial")
        self.assertEqual(self.reply(b'{"DOI":"10.0000/another"}'), "other_doi")

    def test_registry_garbage_and_size_limits(self):
        for raw in (b'{"DOI":"10.0000/trial","DOI":"10.0000/trial"}', b"<html>", b"null", b"\xff",
                    b'{"DOI":"10.0000/trial","count":NaN}', b'{"DOI":"10.0000/trial","author":[42]}'):
            self.assertEqual(self.reply(raw), "invalid_response")
        with patch.object(lookup, "MAX_BYTES", 5):
            self.assertEqual(self.reply(b'{"DOI":"10.0000/trial"}'), "large_response")

    def test_transport_failure_never_becomes_a_claim_about_the_paper(self):
        for code, status in [(302, "redirect"), (403, "access_denied"), (404, "not_found"),
                             (429, "rate_limited"), (500, "service_error"), (503, "service_error"),
                             (None, "timeout"), (0, "unavailable")]:
            with self.subTest(code=code), patch.object(lookup, "build_opener") as opener:
                error = HTTPError("", code, "details", {}, None) if code else (TimeoutError() if code is None else OSError())
                opener.return_value.open.side_effect = error
                self.assertEqual(lookup.lookup("openalex", "10.0000/trial"), status)

    def test_rate_limited_batch_stops_and_each_doi_is_requested_once(self):
        keys = ["10.0000/a", "10.0000/a", "10.0000/b", "10.0000/c"]
        with patch.object(lookup.time, "sleep") as wait, patch.object(lookup, "lookup") as get:
            get.side_effect = ["not_found", "rate_limited"]
            result = lookup.fetch("crossref", keys)
            self.assertEqual(get.call_count, 2)
            wait.assert_called_once_with(0.25)
            self.assertEqual(list(result.values()), ["not_found", "rate_limited", "skipped_after_error"])
