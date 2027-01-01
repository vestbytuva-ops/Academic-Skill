"""No network calls or real publication. Simulate release-state changes and conflicts."""
import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from tools import release_assets as assets, release_check as check

TAG, SHA, RID = "v6.1.2", "a" * 40, 83
FILES = {name: name.encode() for name in assets.FILES[:-1]}
FILES["SHA256SUMS"] = check.checksums(FILES)
DIGEST = hashlib.sha256(FILES["SHA256SUMS"]).hexdigest()


class Draft:
    def __init__(self):
        self.head = SHA
        self.release_data = {"id": RID, "tag_name": TAG, "draft": True, "prerelease": False}
        self.uploads = []
        self.files = {}

    def tag_commit(self, tag):
        return self.head

    def release(self, rid):
        return self.release_data.copy()

    def assets(self, rid):
        return [{"id": i, "name": n, "size": len(data), "state": "uploaded",
                 "browser_download_url": self.public_url(TAG, n)}
                for i, (n, data) in enumerate(self.files.items(), 1)]

    def download(self, key):
        return list(self.files.values())[key - 1]

    def upload(self, rid, name, data):
        self.uploads.append(name)
        self.files[name] = data

    def public_url(self, tag, name):
        return "https://example.invalid/" + tag + "/" + name

    def public_download(self, link):
        return self.files[link.rsplit("/", 1)[1]]


class AttachmentPlan(unittest.TestCase):
    def setUp(self):
        self.api = Draft()

    def attach(self):
        return assets.reconcile(self.api, RID, TAG, SHA, FILES, mode="attach", approval=f"ATTACH {TAG} {RID}")

    def test_staging_requires_the_exact_checksum_from_the_other_job(self):
        with TemporaryDirectory() as temporary:
            folder = Path(temporary)
            for name, data in FILES.items():
                (folder / name).write_bytes(data)
            self.assertEqual(assets.validated_assets(folder, DIGEST), FILES)
            with self.assertRaisesRegex(ValueError, "approved"):
                assets.validated_assets(folder, "0" * 64)
            (folder / assets.FILES[0]).write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "approved"):
                assets.validated_assets(folder, DIGEST)

    def test_default_is_read_only_and_partial_resume_never_replaces(self):
        self.assertEqual(assets.reconcile(self.api, RID, TAG, SHA, FILES), list(FILES))
        with self.assertRaisesRegex(ValueError, "confirmation"):
            assets.reconcile(self.api, RID, TAG, SHA, FILES, mode="attach", approval="yes")
        self.assertEqual(self.api.uploads, [])
        existing = assets.FILES[1]
        self.api.files[existing] = FILES[existing]
        missing = [name for name in assets.FILES if name != existing]
        self.assertEqual(self.attach(), missing)
        self.assertEqual(self.attach(), [])
        self.assertEqual(self.api.uploads, missing)

    def test_conflict_is_detected_before_any_new_upload(self):
        self.api.files["SHA256SUMS"] = b"!" * len(FILES["SHA256SUMS"])
        with self.assertRaisesRegex(ValueError, "Conflicting"):
            self.attach()
        self.assertFalse(self.api.uploads)

    def test_rejects_ineligible_drafts_and_moved_tags(self):
        for change in ({"draft": False}, {"prerelease": True}, {"tag_name": "v5.1.0"}, {"id": 3}):
            self.api = Draft()
            self.api.release_data.update(change)
            with self.assertRaises(ValueError):
                self.attach()
            self.assertFalse(self.api.uploads)
        self.api.head = "0" * 40
        with self.assertRaisesRegex(ValueError, "Remote tag"):
            self.attach()

    def test_change_after_first_upload_stops_and_can_be_resumed(self):
        upload = self.api.upload

        def interrupted(*args):
            upload(*args)
            self.api.release_data["draft"] = False

        self.api.upload = interrupted
        with self.assertRaisesRegex(ValueError, "ineligible"):
            self.attach()
        self.assertEqual(len(self.api.uploads), 1)
        self.api.upload = upload
        self.api.release_data["draft"] = True
        self.assertEqual(self.attach(), list(assets.FILES[1:]))

    def test_published_downloads_are_read_only_and_require_actual_link_bytes(self):
        self.api.release_data["draft"] = False
        self.api.files = FILES.copy()
        verify = lambda: assets.reconcile(self.api, RID, TAG, SHA, FILES, mode="published")
        self.assertFalse(verify())
        self.api.public_download = lambda url: b"sign-in page"
        with self.assertRaisesRegex(ValueError, "Public URL"):
            verify()
        self.assertFalse(self.api.uploads)
