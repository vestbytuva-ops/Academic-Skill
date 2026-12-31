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

class ReleaseFiles(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = release.expected_assets()

    def test_independent_builds_match_and_extract_to_the_same_skill(self):
        self.assertEqual(self.files, release.expected_assets())
        release.verify_extracted(self.files, VERSION)
        with self.assertRaisesRegex(ValueError, "VERSION"):
            release.verify_extracted(self.files, "999.999.999")

    def test_verify_downloaded_bytes_and_never_replace_existing_files(self):
        with TemporaryDirectory() as temporary, patch.object(build, "build", return_value=[]) as check:
            folder = Path(temporary) / "new"
            sums = release.check_uploads(TAG, stage=folder)
            check.assert_called_once_with(check=True)
            self.assertEqual([s.split("  ")[1] for s in sums.splitlines()], list(release.ARCHIVES))
            self.assertEqual(release.check_uploads(TAG, downloads=folder), sums)
            with self.assertRaises(FileExistsError):
                release.check_uploads(TAG, stage=folder)
            for name, data in self.files.items():
                (folder / name).write_bytes(b"!" + data[1:])
                with self.assertRaisesRegex(ValueError, "Unexpected bytes"):
                    release.verify_folder(folder, self.files)
                (folder / name).write_bytes(data)
            (folder / "source.zip").write_bytes(b"extra")
            with self.assertRaisesRegex(ValueError, "exactly"):
                release.verify_folder(folder, self.files)

    def test_stale_build_stops_before_staging(self):
        with TemporaryDirectory() as temporary, patch.object(build, "build", return_value=["Stale archive"]):
            folder = Path(temporary) / "new"
            with self.assertRaisesRegex(ValueError, "Stale archive"):
                release.check_uploads(TAG, stage=folder)
            self.assertFalse(folder.exists())

    def test_archive_paths_are_portable_even_if_runner_temp_has_an_alias(self):
        release.check_member_names(["academic-skill/a.md", "academic-skill/b.md"])
        for names in (["/root"], ["D:/path"], ["dir:a"], ["a\\b"], ["../f"], ["x/../../f"], ["a//b"],
                      ["x/."], ["a", "A"], ["a.md", "a.md"], ["x /foo"]):
            with self.subTest(names=names), self.assertRaises(ValueError):
                release.check_member_names(names)
        with TemporaryDirectory() as tmp:
            alias = Path(tmp) / "nested"
            alias.mkdir()
            with patch.object(release, "TemporaryDirectory") as folder:
                folder.return_value.__enter__.return_value = str(alias / "..")
                release.verify_extracted(self.files, VERSION)
