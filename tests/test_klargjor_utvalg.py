"""Prepare local selection logs without copying notes or making eligibility decisions."""

import json
import subprocess
import sys
import unittest
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

SKILL = Path(__file__).resolve().parents[1] / "skills/academic-skill"
with patch.object(sys, "path", [str(SKILL / "scripts"), *sys.path]):
    import klargjor_utvalg as importer


class ReferenceImport(unittest.TestCase):
    def setUp(self):
        plan = importer.read_json(SKILL / "assets/litteraturutvalg.json")
        self.plan = {k: v for k, v in plan.items() if k != "records"}
        self.plan["searches"][0]["hits"] = 1
        self.plan["searches"][1]["hits"] = 2
        self.a = [{"id": 3, "title": "Øvelse", "DOI": "10.0000/ABC", "note": "private"}]
        self.b = [{"id": "3", "title": "Other title", "DOI": "https://doi.org/10.0000/abc"},
                  {"id": "4", "title": "Øvelse"}]

    def test_matches_identifiers_across_exports_without_merging_or_importing_notes(self):
        log, summary = importer.prepare(self.plan, [("A", self.a), ("B", self.b)])
        self.assertEqual(summary, {"added": 3, "possible_duplicates": [["A.1", "B.1"]], "export_gaps": {}})
        self.assertEqual([r["id"] for r in log["records"]], ["A.1", "B.1", "B.2"])
        self.assertEqual([r["original_id"] for r in log["records"]], ["3", "3", "4"])
        self.assertEqual({r["status"] for r in log["records"]}, {"pending_screen"})
        self.assertNotIn("private", json.dumps(log))
        result = importer.audit(log)
        self.assertEqual(result["flow"]["screened"], 0)
        self.assertEqual(result["flow"]["pending_screen"], 3)

    def test_reused_source_keys_are_local_to_one_export_and_never_collapse_records(self):
        self.b[0]["id"] = self.b[1]["id"] = "private-source-key"
        log, summary = importer.prepare(self.plan, [("A", self.a), ("B", self.b)])
        self.assertEqual(summary["reused_original_ids"], [["B.1", "B.2"]])
        self.assertNotIn("private-source-key", str(summary))
        self.assertEqual(len(log["records"]), 3)
        self.assertEqual([row["status"] for row in log["records"]], ["pending_screen"] * 3)
        self.b[0]["id"], self.b[1]["id"] = 3, "3"
        _, summary = importer.prepare(self.plan, [("A", self.a), ("B", self.b)])
        self.assertEqual(summary["reused_original_ids"], [["B.1", "B.2"]])

    def test_title_matches_survive_case_and_spacing_but_never_resolve_identity(self):
        self.a[0]["title"] = "Måling i nord"
        self.b[1]["title"] = "MA\u030aLING  i\tnord"
        rows = [("A", self.a), ("B", self.b)]
        original = deepcopy(rows)
        log, summary = importer.prepare(self.plan, rows, match_titles=True)
        self.assertEqual(summary["matching_titles"], [{"records": ["A.1", "B.2"], "different_dois": False}])
        self.assertEqual(rows, original)
        self.assertNotIn("nord", str(summary))
        self.b[1]["DOI"] = "10.0000/other"
        self.assertTrue(importer.prepare(self.plan, rows, match_titles=True)[1]["matching_titles"][0]["different_dois"])
        log["records"][2].update(status="duplicate", reason="Checked", duplicate_of="A.1")
        self.assertEqual(importer.title_candidates(log["records"]), [])

    def test_same_doi_is_not_reported_twice_and_title_symbols_are_retained(self):
        self.b[0]["title"] = self.a[0]["title"]
        self.b[1]["title"] += "+"
        _, summary = importer.prepare(self.plan, [("A", self.a), ("B", self.b)], match_titles=True)
        self.assertEqual(summary["matching_titles"], [])
        self.assertEqual(summary["possible_duplicates"], [["A.1", "B.1"]])

    def test_updates_keep_the_old_log_and_its_decisions(self):
        log, summary = importer.prepare(self.plan, [("A", self.a)])
        self.assertEqual(summary["export_gaps"], {"B": 2})
        log["records"][0].update(status="excluded_screen", reason="Wrong population")
        original = deepcopy(log)
        updated, summary = importer.prepare(log, [("B", self.b[:1])])
        self.assertEqual(summary["export_gaps"], {"B": 1})
        self.assertEqual(summary["possible_duplicates"], [["A.1", "B.1"]])
        self.assertEqual(updated["records"][0], original["records"][0])
        self.assertEqual(log, original)

    def test_unknown_repeated_oversize_and_malformed_exports_fail(self):
        for exports in ([("X", [])], [("A", []), ("A", [])], [("A", self.b)], [("A", {})],
                        [("A", [{"id": "no-title"}])], [("A", [{"title": "no ID"}])]):
            with self.subTest(exports=exports), self.assertRaises(ValueError):
                importer.prepare(self.plan, exports)
        log, _ = importer.prepare(self.plan, [("A", self.a)])
        with self.assertRaisesRegex(ValueError, "already imported"):
            importer.prepare(log, [("A", self.a)])

    def test_cli_creates_one_new_file_and_preserves_existing_files(self):
        with TemporaryDirectory() as directory:
            folder = Path(directory)
            files = {"plan.json": self.plan, "a.json": self.a, "b.json": self.b}
            for name, data in files.items():
                (folder / name).write_text(json.dumps(data), encoding="utf-8")
            command = [sys.executable, "-B", "-X", "utf8", str(SKILL / "scripts/klargjor_utvalg.py"),
                       "plan.json", "--export", "A", "a.json", "--export", "B", "b.json", "--output"]
            result = subprocess.run([*command, "log.json"], cwd=folder, check=True, capture_output=True)
            self.assertEqual(json.loads(result.stdout)["added"], 3)
            self.assertEqual(len(importer.read_json(folder / "log.json")["records"]), 3)
            for name, data in files.items():
                result = subprocess.run([*command, name], cwd=folder, capture_output=True)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(importer.read_json(folder / name), data)
