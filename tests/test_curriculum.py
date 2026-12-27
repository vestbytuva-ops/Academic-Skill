"""Check the offline authority directory and curriculum routing."""

import json
from pathlib import Path
import unicodedata
import unittest
from urllib.parse import urlsplit

SKILL = Path(__file__).resolve().parents[1] / "skills/academic-skill"
DIRECTORY = json.loads((SKILL / "assets/curriculum.json").read_text(encoding="utf-8"))


class DirectoryTests(unittest.TestCase):
    def check_entries(self, entries):
        seen = set()
        for name, entry in entries.items():
            with self.subTest(name=name):
                for label in [name, *entry.get("aliases", [])]:
                    key = " ".join(unicodedata.normalize("NFKC", label).casefold().split())
                    self.assertTrue(key)
                    self.assertNotIn(key, seen)
                    seen.add(key)
                if "question" in entry:
                    self.assertTrue(entry["question"].strip())
                    self.assertNotIn("url", entry)
                    self.check_entries(entry.get("regions", {}))
                else:
                    self.assertNotIn("regions", entry)
                    self.assertTrue(entry["authority"].strip())
                    self.assertTrue(entry["check"].strip())
                    url = urlsplit(entry["url"])
                    self.assertEqual(url.scheme, "https")
                    self.assertTrue(url.hostname)
                    self.assertIsNone(url.username)
                    self.assertFalse(url.query)

    def test_aliases_are_unique_in_scope_and_sources_have_context(self):
        self.check_entries(DIRECTORY["systems"])
        self.check_entries(DIRECTORY["programmes"])
