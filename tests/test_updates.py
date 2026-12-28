"""Exercise update notices without requesting a release or touching a user's cache."""

import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/academic-skill/scripts"
with patch.object(sys, "path", [str(SCRIPTS), *sys.path]):
    import check_updates as updates


def release(tag="v4.10.0", **fields):
    return json.dumps({"tag_name": tag, "prerelease": False, "draft": False, **fields}).encode()


class UpdateTests(unittest.TestCase):
    def setUp(self):
        area = tempfile.TemporaryDirectory()
        self.addCleanup(area.cleanup)
        self.root = Path(area.name)
        self.file = self.root / "release.json"
        self.version = self.root / "VERSION"
        self.version.write_text("4.9.0\n", encoding="utf-8")
        self.start_patch(patch.object(updates, "VERSION", self.version))
        self.start_patch(patch.object(os, "environ", {"ACADEMIC_SKILL_NO_UPDATE_CHECK": ""}))
        self.opener = self.start_patch(patch.object(updates, "build_opener"))
        self.open = self.opener.return_value.open
        self.cache = self.root / "cache" / "latest.json"
        self.location = self.start_patch(patch.object(updates, "cache_path", return_value=self.cache))

    def start_patch(self, context):
        self.addCleanup(context.stop)
        return context.start()

    def test_numeric_comparison_and_historical_tags(self):
        for local, remote, status in (
            ("4.9.0", "v4.10.0", "outdated"),
            ("4.10.9", "4.10.10", "outdated"),
            ("4.99.1", "v5.0.0", "outdated"),
            ("4.10.0", "v4.9.0", "ahead"),
            ("5.0.0", "v4.8.0", "ahead"),
            ("4.5.0", "v4.5", "current"),
            ("4.0.0", "v4", "current"),
            ("4.8.0", "v4.8.0", "current"),
        ):
            with self.subTest(local=local, remote=remote):
                self.version.write_text(local, encoding="utf-8")
                self.file.write_bytes(release(remote))
                result = updates.check(self.file)
                self.assertEqual(result["status"], status)
                self.assertEqual(result["latest"], remote.removeprefix("v"))
                self.assertEqual("url" in result, status == "outdated")

    def test_untrusted_or_ambiguous_metadata_cannot_trigger_a_warning(self):
        for content in (
            b"\xff", b"[]", b"{}", b'{"tag_name":"v5.0.0"}', b'{"tag_name":NaN}',
            b'{"tag_name":"v5","tag_name":"v6","draft":false,"prerelease":false}',
            release(None), release(50), release("v5.1.0-beta.1"), release("v5.01.0"),
            release("v5.0.0\nscript"), release("v6.0.0.0"), release("v６.0.0"),
            release(prerelease=True), release(draft=True), release(draft="false"),
            release(prerelease=0), release(html_url="https://example.org/"),
            release() + b" " * updates.MAX_BYTES,
        ):
            with self.subTest(content=content[:100]):
                self.file.write_bytes(content)
                result = updates.check(self.file)
                self.assertEqual(result, {"installed": "4.9.0", "source": "file", "status": "unknown"})

    def test_missing_or_invalid_installation_cannot_be_treated_as_old(self):
        self.file.write_bytes(release())
        self.version.unlink()
        self.assertEqual(updates.check(self.file), {"source": "installation", "status": "unknown"})
        self.version.write_text("4.9.0-rc.1", encoding="utf-8")
        self.assertEqual(updates.check(self.file), {"source": "installation", "status": "unknown"})

    def test_offline_cli_reads_the_installation_from_another_working_directory(self):
        scripts = self.root / "scripts"
        scripts.mkdir()
        for name in ("check_updates.py", "forskningsdata.py"):
            shutil.copyfile(SCRIPTS / name, scripts / name)
        self.file.write_bytes(release(html_url=f"{updates.RELEASES}/tag/v4.10.0", body="Untrusted text"))
        command = [sys.executable, "-B", str(scripts / "check_updates.py"), "--release-file", str(self.file)]
        output = json.loads(subprocess.check_output(command, cwd=SCRIPTS))
        self.assertEqual(output, {
            "status": "outdated", "source": "file", "installed": "4.9.0", "latest": "4.10.0",
            "url": "https://github.com/vestbytuva-ops/Academic-Skill/releases/latest",
        })

    def test_public_request_omits_credentials_and_installation_information(self):
        os.environ["GITHUB_TOKEN"] = "unused"
        response = io.BytesIO(release(body="untrusted release notes"))
        response.status = 200
        self.open.return_value = response
        result = updates.check()
        self.assertEqual((result["status"], result["source"]), ("outdated", "github"))
        self.assertNotIn("untrusted", json.dumps(result))
        self.assertTrue(response.closed)
        self.open.assert_called_once()
        (request,), kwargs = self.open.call_args
        self.assertEqual(request.full_url, "https://api.github.com/repos/vestbytuva-ops/Academic-Skill/releases/latest")
        self.assertEqual(request.get_method(), "GET")
        self.assertIsNone(request.data)
        self.assertEqual(request.headers, {
            "User-agent": "Academic-Skill-update-check", "Accept": "application/vnd.github+json",
        })
        self.assertEqual(kwargs, {"timeout": 2})
        (handler,), _ = self.opener.call_args
        self.assertIsNone(handler.redirect_request(request, None, 302, "", {}, "https://example.org/"))

    def test_transport_errors_and_invalid_data_do_not_claim_currency(self):
        for code in (302, 403, 404, 429, 503):
            error = HTTPError("", code, "private details", {}, io.BytesIO(b"private details"))
            self.open.side_effect = error
            self.assertIsNone(updates.fetch_release())
            self.assertTrue(error.fp.closed)
        for error in (TimeoutError(), OSError(), updates.HTTPException()):
            self.open.side_effect = error
            self.assertIsNone(updates.fetch_release())
        self.open.side_effect = None
        for status, data in ((204, release()), (200, b"invalid"), (200, release(draft=True))):
            response = io.BytesIO(data)
            response.status = status
            self.open.return_value = response
            self.assertIsNone(updates.fetch_release())
            self.assertTrue(response.closed)

    def test_offline_input_never_falls_back_to_the_network(self):
        self.assertEqual(updates.check(self.file)["status"], "unknown")
        self.version.unlink()
        self.assertEqual(updates.check()["status"], "unknown")
        self.opener.assert_not_called()

    def test_opt_out_still_allows_a_local_comparison(self):
        os.environ["ACADEMIC_SKILL_NO_UPDATE_CHECK"] = "1"
        self.assertEqual(updates.check()["status"], "disabled")
        self.assertEqual(updates.check(refresh=True)["status"], "disabled")
        self.file.write_bytes(release())
        self.assertEqual(updates.check(self.file)["status"], "outdated")
        self.opener.assert_not_called()
        self.location.assert_not_called()

    def test_release_cache_recomputes_status_after_an_installation_change(self):
        with patch.object(updates.time, "time", return_value=100000) as clock:
            response = io.BytesIO(release(body="untrusted release notes"))
            response.status = 200
            self.open.return_value = response
            self.assertEqual(updates.check()["status"], "outdated")
            self.assertEqual(json.loads(self.cache.read_bytes()), {"latest": "4.10.0", "checked": 100000})
            self.version.write_text("4.10.0\n", encoding="utf-8")
            clock.return_value += 24 * 3600 - 1
            cached = updates.check()
            self.assertEqual((cached["status"], cached["source"]), ("current", "cache"))
            self.open.assert_called_once()
            clock.return_value += 1
            self.open.side_effect = TimeoutError()
            unavailable = updates.check()
            self.assertEqual((unavailable["status"], unavailable["source"]), ("unknown", "github"))
            self.assertNotIn("latest", unavailable)
            self.assertEqual(self.open.call_count, 2)

    def test_failures_are_cached_briefly_and_can_be_refreshed(self):
        self.open.side_effect = OSError()
        with patch.object(updates.time, "time", return_value=100000) as clock:
            self.assertEqual(updates.check()["source"], "github")
            clock.return_value += 899
            self.assertEqual(updates.check(), {"installed": "4.9.0", "status": "unknown", "source": "cache"})
            self.open.assert_called_once()
            clock.return_value += 1
            self.assertEqual(updates.check()["source"], "github")
            self.assertEqual(updates.check(refresh=True)["source"], "github")
            self.assertEqual(self.open.call_count, 3)

    def test_a_malformed_or_future_cache_cannot_supply_a_version(self):
        self.cache.parent.mkdir()
        self.open.side_effect = OSError()
        for content in (b"{", b"{}", b'{"latest":"99","checked":9999999999999}',
                        b'{"latest":"99.10-bad","checked":100000}'):
            self.cache.write_bytes(content)
            with patch.object(updates.time, "time", return_value=100000):
                self.assertEqual(updates.check(), {"installed": "4.9.0", "status": "unknown", "source": "github"})

    def test_unwritable_or_missing_cache_does_not_discard_a_real_release(self):
        self.cache.parent.write_text("Existing file", encoding="utf-8")
        with patch.object(updates, "fetch_release", return_value="4.10.0"):
            self.assertEqual(updates.check()["status"], "outdated")
            self.assertEqual(self.cache.parent.read_text(encoding="utf-8"), "Existing file")
            self.location.side_effect = RuntimeError("No home directory")
            self.assertEqual(updates.check()["status"], "outdated")
