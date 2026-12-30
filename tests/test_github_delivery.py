"""Mock only the HTTP boundary of the release client."""
from io import BytesIO
import json
import unittest
from unittest.mock import Mock
from urllib.error import HTTPError

from tools.github_delivery import GitHub


def reply(data, status=200):
    stream = BytesIO(data if isinstance(data, bytes) else json.dumps(data).encode())
    stream.status = status
    return stream


def redirect(url):
    return HTTPError("https://api.github.com/", 302, "Found", {"Location": url}, BytesIO())


class GitHubTransport(unittest.TestCase):
    def setUp(self):
        self.api = GitHub("example/repo", "dummy")
        self.api.opener = Mock()

    def test_download_passes_no_credentials_to_signed_storage_or_public_urls(self):
        transport = self.api.opener.open
        transport.side_effect = [redirect("https://release-assets.githubusercontent.com/a?sig=fixture"),
                                 reply(b"archive"), reply(b"public")]
        self.assertEqual(self.api.download(34), b"archive")
        self.assertEqual(self.api.public_download(self.api.public_url("v5.0.0", "test")), b"public")
        headers = [call.args[0].get_header("Authorization") for call in transport.call_args_list]
        self.assertEqual(headers, ["Bearer dummy", None, None])

    def test_rejects_foreign_redirects_and_never_replays_uploads(self):
        for target in ("https://example.org/", "http://objects.githubusercontent.com/x",
                       "https://attacker@objects.githubusercontent.com/x"):
            self.api.opener.open.side_effect = redirect(target)
            with self.assertRaisesRegex(ValueError, "host"):
                self.api.download(10)
        self.api.opener.open.reset_mock()
        self.api.opener.open.side_effect = redirect("https://objects.githubusercontent.com/a")
        with self.assertRaisesRegex(ValueError, "HTTP 302"):
            self.api.upload(6, "SHA256SUMS", b"manifest")
        self.api.opener.open.assert_called_once()

    def test_annotation_and_paginated_assets_are_resolved_explicitly(self):
        self.api.opener.open.side_effect = [
            reply({"ref": "refs/tags/v1.0.0", "object": {"type": "tag", "sha": "b" * 40}}),
            reply({"object": {"type": "commit", "sha": "a" * 40}}),
            reply([{"id": n} for n in range(100)]), reply([{"id": 100}]),
        ]
        self.assertEqual(self.api.tag_commit("v1.0.0"), "a" * 40)
        self.assertEqual(len(list(self.api.assets(3))), 101)

    def test_write_targets_only_the_exact_release_asset_endpoint(self):
        with self.assertRaises(ValueError):
            self.api.upload(6, "unrelated.txt", b"file")
        self.api.opener.open.return_value = reply({"name": "SHA256SUMS", "state": "uploaded"}, 201)
        self.api.upload(6, "SHA256SUMS", b"manifest")
        req = self.api.opener.open.call_args.args[0]
        self.assertEqual(req.full_url, "https://uploads.github.com/repos/example/repo/releases/6/assets?name=SHA256SUMS")
        self.assertEqual(req.get_method(), "POST")
        self.assertEqual(req.data, b"manifest")
        with self.assertRaises(ValueError):
            GitHub("owner/../redirect")

    def test_interruption_does_not_disclose_the_signed_url_or_token(self):
        self.api.opener.open.side_effect = TimeoutError("sensitive link")
        with self.assertRaisesRegex(ValueError, "interrupted") as problem:
            self.api.download(1)
        self.assertNotIn("sensitive", str(problem.exception))
