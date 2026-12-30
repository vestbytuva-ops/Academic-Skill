"""Release tests simulate refs. No real tags, releases or external writes."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from tools import build, release_check as release

COMMIT = "a" * 40
VERSION = json.loads((build.ROOT / "plugin.json").read_text(encoding="utf-8"))["version"]
TAG = "v" + VERSION


class ReleaseIdentity(unittest.TestCase):
    def test_full_refs_and_peeled_tag_are_required(self):
        with patch.object(release, "git", side_effect=[COMMIT, COMMIT, ""]) as git:
            self.assertEqual(release.verify_identity(TAG, expected_commit=COMMIT), COMMIT)
            self.assertEqual(git.call_args_list[1].args, ("rev-parse", "--verify", "refs/tags/" + TAG + "^{commit}"))

    def test_malformed_input_fails_before_git(self):
        for bad in ("v01.2.3", "v1.2", "v1.2.3-rc", "v1.2.3\n", "HEAD", "--help", "refs/tags/" + TAG, None):
            with self.subTest(value=bad), patch.object(release, "git") as git, self.assertRaises(ValueError):
                release.verify_identity(bad)
            git.assert_not_called()

    def test_moving_tag_dirty_index_and_wrong_manifest_fail(self):
        for tag, outputs, approved in (
            (TAG, [COMMIT, "b" * 40], COMMIT),
            (TAG, [COMMIT, COMMIT], "b" * 40),
            (TAG, [COMMIT, COMMIT, " M skills/file"], COMMIT),
            (TAG, [COMMIT, COMMIT, "?? scratch"], COMMIT),
            ("v9999999.0.0", [COMMIT, COMMIT, ""], COMMIT),
        ):
            with patch.object(release, "git", side_effect=outputs), self.assertRaises(ValueError):
                release.verify_identity(tag, expected_commit=approved)

    def test_each_generated_file_is_checked_without_repairing_it(self):
        for path, content in build.generated_files():
            def stale(target):
                return b"old" if target == path else original(target)
            original = build.read_bytes
            with (self.subTest(path=path), patch.object(release, "git", side_effect=[COMMIT, COMMIT, ""]),
                  patch.object(build, "read_bytes", side_effect=stale),
                  patch.object(build, "write_output") as write, self.assertRaisesRegex(ValueError, "stale")):
                release.verify_identity(TAG)
            write.assert_not_called()
            self.assertEqual(original(path), content)
