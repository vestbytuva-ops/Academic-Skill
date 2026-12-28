"""Check Devin handoffs using fictional briefs and offline responses."""

from contextlib import redirect_stderr, redirect_stdout
from io import BytesIO, StringIO
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

SKILL = Path(__file__).resolve().parents[1] / "skills/academic-skill"
with patch.object(sys, "path", [str(SKILL / "scripts"), *sys.path]):
    import devin


class Handoffs(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "brief.json"
        self.example = SKILL / "assets/devin.json"
        self.brief = dict(devin.read_brief(self.example), repository="research/tools", task="Vérifier π.")
        self.path.write_text(json.dumps(self.brief), encoding="utf-8")
        self.args = [str(self.path), "--max-acu", "2"]
        # Isolate the test without clearing and rewriting the Windows process environment.
        env = patch.object(os, "environ", {"DEVIN_ORG_ID": "org-test"})
        env.start()
        self.addCleanup(env.stop)
        mock = patch.object(devin, "HTTPSConnection")
        self.https = mock.start()
        self.addCleanup(mock.stop)
        self.connection = self.https.return_value

    def invoke(self, *args):
        output = StringIO()
        with redirect_stdout(output):
            devin.main(args)
        return json.loads(output.getvalue())

    def rejected(self, *args):
        output = StringIO()
        with redirect_stdout(output), redirect_stderr(output), self.assertRaises(SystemExit) as error:
            devin.main(args)
        self.assertEqual(error.exception.code, 2)
        self.assertNotIn("private", output.getvalue())
        self.assertNotIn("Vérifier", output.getvalue())
        return output.getvalue()

    def test_preview_without_credentials_or_network(self):
        del os.environ["DEVIN_ORG_ID"]
        with patch("socket.create_connection") as connect:
            example = self.invoke("preview", str(self.example), "--max-acu", "1")
            preview = self.invoke("preview", *self.args)
        connect.assert_not_called()
        self.https.assert_not_called()
        self.assertFalse(example["sent"])
        self.assertIsNone(preview["organization"])
        self.assertNotIn("review_code", preview)
        self.assertIn("Vérifier π.", preview["body"]["prompt"])
        self.assertEqual(preview["body"]["max_acu_limit"], 2)
        self.assertFalse(preview["body"]["memory_enabled"])

    def test_reject_ambiguous_sensitive_and_large_briefs_without_echoing_them(self):
        for raw in ('{"private":1,"private":2}', "{" * 1500, "x" * 8193, "null",
                    json.dumps(dict(self.brief, checks=None)),
                    json.dumps(dict(self.brief, task="line\nprivate")),
                    json.dumps(dict(self.brief, task="cog_private")),
                    json.dumps(dict(self.brief, repository="https://private@example.org/test")),
                    json.dumps(dict(self.brief, attachment_urls=["private"]))):
            with self.subTest(raw=raw[:40]):
                self.path.write_text(raw, encoding="utf-8")
                self.rejected("preview", *self.args)

    def test_limit_must_be_positive(self):
        for limit in ("0", "-1", "0.2"):
            self.rejected("preview", str(self.path), "--max-acu", limit)

    def test_piped_cli_preview_preserves_the_original_language_on_legacy_consoles(self):
        result = subprocess.run(
            [sys.executable, "-B", "-S", str(SKILL / "scripts/devin.py"), "preview", *self.args],
            env=dict(os.environ, PYTHONIOENCODING="cp1252"), capture_output=True, check=True)
        self.assertEqual(json.loads(result.stdout.decode("utf-8")), self.invoke("preview", *self.args))

    def prepare(self):
        self.preview = self.invoke("preview", *self.args)
        self.https.assert_not_called()
        self.confirm = ["--confirm", self.preview["review_code"]]
        os.environ["DEVIN_API_KEY"] = "cog_private"
        self.reply = {
            "org_id": "org-test", "session_id": "devin-demo", "status": "running",
            "status_detail": "waiting_for_approval", "url": "https://app.devin.ai/sessions/demo",
            "title": "private", "structured_output": {"instructions": "private"},
        }

    def response(self, body, status=200):
        stream = BytesIO(body if isinstance(body, bytes) else json.dumps(body).encode())
        stream.status = status
        self.connection.getresponse.return_value = stream
        return stream

    def test_confirmation_matches_only_the_reviewed_budget_task_and_organization(self):
        self.prepare()
        self.rejected("create", *self.args)
        self.rejected("create", *self.args, "--conf", self.preview["review_code"])
        self.rejected("create", str(self.example), "--max-acu", "2", *self.confirm)
        self.rejected("create", str(self.path), "--max-acu", "3", *self.confirm)
        os.environ["DEVIN_ORG_ID"] = "org-other"
        self.rejected("create", *self.args, *self.confirm)
        os.environ["DEVIN_ORG_ID"] = "org-test"
        self.path.write_text(json.dumps(dict(self.brief, task="Changed task.")), encoding="utf-8")
        self.rejected("create", *self.args, *self.confirm)
        self.https.assert_not_called()

    def test_missing_credentials_and_path_characters_stop_before_a_request(self):
        self.prepare()
        for key in ("", "legacy", "cog_private\nForwarded: x"):
            os.environ["DEVIN_API_KEY"] = key
            self.rejected("create", *self.args, *self.confirm)
        os.environ["DEVIN_API_KEY"] = "cog_private"
        for session in ("demo", "devin-../test", "devin-a%2f", "devin-a?private"):
            self.rejected("status", session)
        for org in ("", "org-abc/../test", "org-abc#private"):
            os.environ["DEVIN_ORG_ID"] = org
            self.rejected("status", "devin-demo")
        self.https.assert_not_called()

    def test_post_sends_only_the_reviewed_fields_once(self):
        self.prepare()
        response = self.response(self.reply)
        summary = self.invoke("create", *self.args, *self.confirm)
        self.https.assert_called_once_with("api.devin.ai", timeout=15)
        self.connection.request.assert_called_once()
        args, kwargs = self.connection.request.call_args
        self.assertEqual(args, ("POST", "/v3/organizations/org-test/sessions"))
        self.assertEqual(kwargs["headers"], {"Accept": "application/json",
                                             "Authorization": "Bearer cog_private",
                                             "Content-Type": "application/json"})
        body = json.loads(kwargs["body"])
        self.assertEqual(body, self.preview["body"])
        self.assertEqual(set(body), {"prompt", "max_acu_limit", "memory_enabled"})
        self.assertNotIn("private", body["prompt"])
        self.assertEqual(summary, {k: self.reply[k] for k in ("session_id", "url", "status", "status_detail")})
        self.assertTrue(response.closed)
        self.connection.close.assert_called_once()

    def test_status_get_does_not_publish_untrusted_output_or_links(self):
        self.prepare()
        self.response(dict(self.reply, url="https://app.devin.ai/sessions/demo?private",
                           status_detail="private"))
        result = self.invoke("status", "devin-demo")
        self.assertEqual(result, {"session_id": "devin-demo", "status": "running"})
        self.connection.request.assert_called_once_with(
            "GET", "/v3/organizations/org-test/sessions/devin-demo", body=None,
            headers={"Accept": "application/json", "Authorization": "Bearer cog_private"})

    def test_status_rejects_mismatched_oversized_and_invalid_responses(self):
        self.prepare()
        for reply in (dict(self.reply, org_id="org-other"), dict(self.reply, session_id="devin-other"),
                      dict(self.reply, status="private"), dict(self.reply, session_id=None),
                      b'{"private": 1, "private":2}', b"null", b"\xff", b"x" * (devin.MAX_RESPONSE_BYTES + 1)):
            with self.subTest(reply=repr(reply)[:40]):
                self.response(reply)
                self.rejected("status", "devin-demo")

    def test_redirects_and_ambiguous_failures_never_retry_or_echo_errors(self):
        self.prepare()
        for status in (302, 403, 429, 503, 200, None):
            with self.subTest(status=status):
                self.connection.reset_mock()
                if status:
                    self.response(b"private", status)
                else:
                    self.connection.getresponse.side_effect = TimeoutError("private")
                message = self.rejected("create", *self.args, *self.confirm)
                self.assertIn("before retrying", message)
                self.connection.request.assert_called_once()
                self.connection.close.assert_called_once()
