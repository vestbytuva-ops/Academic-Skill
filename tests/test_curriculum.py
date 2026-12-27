"""Check the offline authority directory and curriculum routing."""

import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from urllib.parse import urlsplit

SKILL = Path(__file__).resolve().parents[1] / "skills/academic-skill"
DIRECTORY = json.loads((SKILL / "assets/curriculum.json").read_text(encoding="utf-8"))
with patch.object(sys, "path", [str(SKILL / "scripts"), *sys.path]):
    import curriculum


class DirectoryTests(unittest.TestCase):
    def check_entries(self, entries):
        seen = set()
        for name, entry in entries.items():
            with self.subTest(name=name):
                for label in [name, *entry.get("aliases", [])]:
                    key = curriculum.key(label)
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


class CurriculumRouting(unittest.TestCase):
    def test_no_defaults_from_language_or_incomplete_context(self):
        for query in ({}, {"region": "CA"}, {"system": "Canada"}, {"system": "UK"},
                      {"system": "USA"}, {"system": "India"}, {"programme": "GCSE"}):
            with self.subTest(query=query):
                result = curriculum.lookup(DIRECTORY, **query)
                self.assertEqual(result["status"], "clarify")
                self.assertIn("question", result)
                self.assertNotIn("url", result)

    def test_named_courses_override_residence_including_unknown_programmes(self):
        result = curriculum.lookup(DIRECTORY, system="Noreg", programme="IB DP")
        self.assertEqual(urlsplit(result["url"]).hostname, "www.ibo.org")
        unknown = curriculum.lookup(DIRECTORY, system="Norway", programme="other syllabus")
        self.assertEqual(unknown["status"], "unlisted")
        self.assertNotIn("url", unknown)
        igcse = curriculum.lookup(DIRECTORY, system="England", programme="IGCSE")
        self.assertEqual(igcse["status"], "clarify")
        self.assertNotIn("url", igcse)

    def test_exact_system_and_region_match_with_local_names(self):
        cases = [
            ("  NOrge  ", "", "www.udir.no"),
            ("United   Kingdom", "Cymru", "hwb.gov.wales"),
            ("UK", "Scotland", "education.gov.scot"),
            ("England", "", "www.gov.uk"),
            ("UK", "Northern Ireland", "www.education-ni.gov.uk"),
            ("Canada", "BC", "curriculum.gov.bc.ca"),
            ("Canada", "Ontario", "www.dcp.edu.gov.on.ca"),
            ("United States", "CA", "www.cde.ca.gov"),
            ("US", "NY", "www.nysed.gov"),
            ("Deutschland", "Bayern", "www.lehrplanplus.bayern.de"),
            ("Peru\u0301", "", "www.minedu.gob.pe"),
            ("日本", "", "www.mext.go.jp"),
            ("South Africa", "", "www.education.gov.za"),
            ("Australia", "NSW", "curriculum.nsw.edu.au"),
        ]
        for system, region, expected in cases:
            with self.subTest(system=system, region=region):
                result = curriculum.lookup(DIRECTORY, system, region)
                self.assertEqual(result["status"], "starting_point")
                self.assertEqual(urlsplit(result["url"]).hostname, expected)

    def test_unlisted_or_conflicting_input_never_selects_a_nearby_authority(self):
        for system, region in [("Norwegian", ""), ("English", ""), ("CA", ""),
                               ("UK", "Ontario"), ("Canada", "CA"), ("US", "Atlantis"),
                               ("Norge and Sweden", ""), ("private-name", "")]:
            with self.subTest(system=system, region=region):
                result = curriculum.lookup(DIRECTORY, system, region)
                self.assertEqual(result["status"], "unlisted")
                self.assertNotIn("url", result)
                self.assertNotIn("private-name", json.dumps(result))

    def test_cli_uses_its_bundled_directory_from_any_working_directory(self):
        with TemporaryDirectory() as folder:
            result = subprocess.run(
                [sys.executable, "-I", "-B", str(SKILL / "scripts/curriculum.py"),
                 "--system", "Norway", "--programme", "Cambridge IGCSE"],
                cwd=folder, capture_output=True, check=True,
            )
            self.assertEqual(json.loads(result.stdout)["name"], "Cambridge International")
            self.assertEqual(list(Path(folder).iterdir()), [])
