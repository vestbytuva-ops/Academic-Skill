"""Exercise update notices without requesting a release or touching a user's cache."""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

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
