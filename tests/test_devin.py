"""Check Devin handoffs using fictional briefs and offline responses."""

from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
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
        env = patch.dict(os.environ, {"DEVIN_ORG_ID": "org-test"}, clear=True)
        env.start()
        self.addCleanup(env.stop)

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
        return output.getvalue()

    def test_preview_without_credentials_or_network(self):
        del os.environ["DEVIN_ORG_ID"]
        with patch("socket.create_connection") as connect:
            example = self.invoke("preview", str(self.example), "--max-acu", "1")
            preview = self.invoke("preview", *self.args)
        connect.assert_not_called()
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
