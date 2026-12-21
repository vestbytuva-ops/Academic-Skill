"""Check selection counts and the distinction between records, reports and studies."""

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
    import sjekk_litteraturutvalg as screening


class LiteratureSelection(unittest.TestCase):
    def setUp(self):
        self.log = screening.read_json(SKILL / "assets/litteraturutvalg.json")
        self.rows = self.log["records"]
        self.searches = self.log["searches"]

    def test_two_reports_can_describe_one_study(self):
        self.rows.reverse()  # A duplicate may precede the retained record.
        result = screening.audit(self.log)
        self.assertEqual(result["flow"], {
            "identified": 7, "exported": 7, "duplicates": 1,
            "pending_screen": 0, "screened": 6, "excluded_screen": 2,
            "reports_sought": 4, "pending_retrieval": 0, "not_retrieved": 1,
            "pending_full_text": 0, "reports_assessed": 3, "excluded_full_text": 1,
            "included_reports": 2, "included_studies": 1,
        })
        self.assertEqual(result["full_text_reasons"], {"Feil målgruppe": 1})
        self.assertEqual(result["reports_by_study"], {"kurs1": ["B3", "A1"]})
        self.assertEqual(result["review"], [])

    def test_one_report_can_describe_multiple_studies(self):
        self.rows[0]["study_ids"].extend(["kurs2", "kurs3"])
        result = screening.audit(self.log)
        self.assertEqual(result["flow"]["included_reports"], 2)
        self.assertEqual(result["flow"]["included_studies"], 3)
        self.assertEqual(result["reports_by_study"]["kurs2"], ["A1"])

    def test_search_details_keep_a_cross_search_duplicate_with_its_original_export(self):
        self.searches[0]["hits"] += 1
        self.searches.append(dict(self.searches[1], id="C", hits=0))
        self.assertNotIn("by_search", screening.audit(self.log))
        result = screening.audit(self.log, details=True)
        by_search = result["by_search"]
        self.assertEqual(by_search["A"]["unexported"], 1)
        self.assertEqual(by_search["A"]["duplicate"], 0)
        self.assertEqual(by_search["B"]["duplicate"], 1)
        self.assertEqual(by_search["A"]["included"], 1)
        self.assertEqual(by_search["B"]["included"], 1)
        self.assertEqual(result["flow"]["included_studies"], 1)
        for key, counts in by_search.items():
            self.assertEqual(sum(counts.values()), result["searches"][key]["hits"])
        self.assertNotIn("title", str(by_search))

    def test_partial_search_and_pending_decisions_stay_in_the_right_stage(self):
        self.searches[0]["hits"] += 2
        for i, stage in enumerate(("screen", "retrieval", "full_text"), 1):
            self.rows[i]["status"] = "pending_" + stage
        result = screening.audit(self.log)
        flow = result["flow"]
        self.assertEqual((flow["identified"], flow["exported"]), (9, 7))
        self.assertEqual((flow["screened"], flow["reports_sought"], flow["reports_assessed"]), (5, 5, 3))
        self.assertEqual(len(result["review"]), 4)
        self.assertIn("A: 2 hits missing from export", result["review"])
        self.assertIn("A4: pending_full_text", result["review"])

    def test_zero_hits_is_an_executed_search(self):
        self.rows.clear()
        self.searches[:] = [dict(self.searches[0], hits=0)]
        result = screening.audit(self.log)
        self.assertEqual(set(result["flow"].values()), {0})
        self.assertEqual(result["review"], [])

    def test_missing_or_inconsistent_fields_are_errors(self):
        cases = [
            ("searches", 0, "hits", True), ("searches", 0, "hits", 3),
            ("searches", 0, "date", "2026-02-29"), ("searches", 1, "id", "A"),
            ("records", 0, "id", "B1"), ("records", 0, "search", "other"),
            ("records", 0, "status", "kept"), ("records", 5, "reason", " "),
            ("records", 5, "location", None), ("records", 0, "study_ids", []),
            ("records", 0, "study_ids", ["a", "b", "a"]), ("records", 0, "study_ids", [False]),
            ("records", 3, "study_ids", ["S1"]), ("records", 0, "duplicate_of", "A2"),
            ("records", 4, "duplicate_of", "B1"), ("records", 4, "duplicate_of", "missing"),
        ]
        for table, index, key, value in cases:
            log = deepcopy(self.log)
            log[table][index][key] = value
            with self.subTest(case=(table, index, key, value)), self.assertRaises(ValueError):
                screening.audit(log)

    def test_duplicate_chains_are_not_silently_collapsed(self):
        self.rows[2].update(status="duplicate", duplicate_of="B1")
        with self.assertRaisesRegex(ValueError, "retained record"):
            screening.audit(self.log)

    def test_cli_distinguishes_incomplete_and_invalid_logs_without_writing(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "log.json"
            for count, code in ((4, 0), (5, 1), (3, 2)):
                self.searches[0]["hits"] = count
                raw = json.dumps(self.log, ensure_ascii=False)
                path.write_text(raw, encoding="utf-8-sig")
                result = subprocess.run(
                    [sys.executable, "-B", "-X", "utf8", str(SKILL / "scripts/sjekk_litteraturutvalg.py"), str(path)],
                    cwd=directory, capture_output=True, encoding="utf-8",
                )
                self.assertEqual(result.returncode, code, result.stderr)
                self.assertEqual(path.read_text(encoding="utf-8-sig"), raw)
                if code == 2:
                    self.assertEqual(result.stdout, "")
                    self.assertIn("more records than hits", result.stderr)
                else:
                    self.assertEqual(bool(json.loads(result.stdout)["review"]), code == 1)
