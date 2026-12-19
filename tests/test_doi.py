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
    import doidata as metadata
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


def crossref_item():
    return {
        "DOI": "10.0000/TRIAL", "title": ["Reading schedules"],
        "issued": {"date-parts": [[2021, 2]]},
        "published-print": {"date-parts": [[2021]]},
        "published-online": {"date-parts": [[2020, 12, 1]]},
        "created": {"date-parts": [[2019]]},
        "author": [{"family": "Håvik", "given": "Liv"}, {"name": "Reading Group"}],
    }


class Crossref(unittest.TestCase):
    def test_distinguishes_print_and_online_years_from_other_events(self):
        item = crossref_item()
        work = metadata.crossref({"message-type": "work", "status": "ok", "message": item})
        self.assertEqual(work, metadata.crossref(item))
        self.assertEqual(work.doi, "10.0000/trial")
        self.assertEqual(work.years, (2020, 2021))
        self.assertEqual(work.title, "Reading schedules")
        self.assertEqual(work.authors, (metadata.Author("Håvik", "Liv"), metadata.Author(literal="Reading Group")))

    def test_does_not_invent_missing_metadata_or_dates(self):
        blank = metadata.crossref({"DOI": "10.0000/empty", "issued": {"date-parts": [[]]}})
        self.assertEqual((blank.years, blank.title, blank.authors), ((), "", ()))
        for invalid in (True, 50, 2020.5, "Jan", "not a date"):
            self.assertIsNone(metadata.first_year({"date-parts": [[invalid]]}))

    def test_api_errors_and_multiple_records_are_not_single_works(self):
        for raw in ([{}], {}, {"message": crossref_item(), "status": "error"},
                    {"message-type": "work-list", "status": "ok", "message": {}},
                    {"DOI": "bad"}, dict(crossref_item(), author="not a list")):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                metadata.crossref(raw)
