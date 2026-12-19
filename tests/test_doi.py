"""Check DOI plans and provider metadata using fictional, offline records."""

import json
import subprocess
import sys
import unittest
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/academic-skill/scripts"
with patch.object(sys, "path", [str(SCRIPTS), *sys.path]):
    import sjekk_doi as doi


class DoiPlan(unittest.TestCase):
    def setUp(self):
        self.items = [
            {"id": 1, "DOI": "https://doi.org/10.0000/R%28a%29?utm_source=discard"},
            {"id": "B", "DOI": "doi: 10.0000/r(a)"},
            {"id": "C", "title": "Private", "note": "Private"},
            {"id": "C", "DOI": "wrong"},
        ]

    def test_plan_retains_coverage_and_deduplicates_requests(self):
        original = deepcopy(self.items)
        result = doi.plan(self.items)
        self.assertEqual(result["unique_dois"], ["10.0000/r(a)"])
        self.assertEqual([row.get("status") for row in result["entries"]],
                         [None, None, "missing_doi", "invalid_doi"])
        self.assertIn("Repeated ID in entries 3, 4", result["bibliography_review"])
        self.assertEqual(self.items, original)
        self.assertNotIn("Private", str(result))

    def test_only_selected_identifiers_are_planned(self):
        rows = doi.plan(self.items, ["B"])["entries"]
        self.assertEqual(rows, [{"entry": 2, "id": "B", "doi": "10.0000/r(a)"}])
        self.assertEqual(doi.plan(self.items, ["C"])["unique_dois"], [])
        with self.assertRaisesRegex(ValueError, "not found"):
            doi.plan(self.items, ["unlisted"])

    def test_cli_defaults_to_a_local_plan_even_with_a_doi(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "list.json"
            path.write_text(json.dumps(self.items[:1]), encoding="utf-8")
            output = subprocess.check_output([sys.executable, "-S", str(SCRIPTS / "sjekk_doi.py"), str(path)])
            self.assertEqual(json.loads(output)["scope"], "plan")
