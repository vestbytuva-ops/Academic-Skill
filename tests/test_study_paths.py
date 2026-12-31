"""Check exact course routes and the choice of a single answer-free practice question."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

SKILL = Path(__file__).resolve().parents[1] / "skills/academic-skill"
with patch.object(sys, "path", [str(SKILL / "scripts"), *sys.path]):
    import curriculum
    import practice
    from practice_review import empty_history, next_question


class UdirRoutes(unittest.TestCase):
    def setUp(self):
        self.directory = json.loads(curriculum.DIRECTORY.read_text(encoding="utf-8"))
        self.portal = curriculum.lookup(self.directory, "Noreg")

    def test_changeover_and_pathway(self):
        for on_date, stage, code, key in [
            ("2026-07-31", "10. trinn", "NOR01-07", "kv920"),
            ("2026-08-01", "10", "NOR01-08", "kv1110"),
            ("2026-11-01", "vg3-sf", "NOR01-08", "kv1114"),
            ("2026-11-01", "Vg3 PB", "NOR01-08", "kv1115"),
            ("2026-11-01", "vg2-yf", "NOR01-08", "kv1111"),
        ]:
            with self.subTest(on_date=on_date, stage=stage):
                result = curriculum.subject_route(self.portal, "Norsk", stage, on_date)
                self.assertEqual((result["code"], result["status"]), (code, "candidate"))
                self.assertEqual(result["url"], f"https://www.udir.no/lk20/{code.lower()}/kompetansemaal-og-vurdering/{key}")
                for field in ("validity", "core_elements", "basic_skills"):
                    self.assertIn(code.lower(), result[field])

    def test_other_systems_and_supplied_programmes_take_precedence(self):
        for programme in ("LK20S", "IB DP", "Unknown syllabus"):
            portal = curriculum.lookup(self.directory, "Norge", programme=programme)
            self.assertEqual(curriculum.subject_route(portal, "norsk", "10", "2026-08-02"), portal)
            self.assertNotIn("kompetansemaal", str(portal))
        portal = curriculum.lookup(self.directory, "Finland")
        self.assertEqual(curriculum.subject_route(portal, "norsk", "10", "2026-08-02"), portal)

    def test_no_guess_for_wrong_code_missing_track_or_uncovered_date(self):
        for subject, stage, when, status in [
            ("Norsk", "vg3", "2026-10-01", "clarify"),
            ("NOR01-07", "10", "2026-08-01", "verify_version"),
            ("engelsk", "10", "2026-07-31", "verify_version"),
            ("matematikk", "vg1", "2026-11-02", "clarify"),
            ("fysikk", "vg1", "2026-11-02", "verify_version"),
            ("engelsk", "10", "", "clarify"),
        ]:
            result = curriculum.subject_route(self.portal, subject, stage, when)
            self.assertEqual(result["status"], status)
            self.assertEqual(result["url"], self.portal["url"])
        with self.assertRaises(ValueError):
            curriculum.subject_route(self.portal, "norsk", "10", "2026-02-29")

    def test_lookup_in_each_subject_and_no_duplicate_sections(self):
        examples = {"naturfag": ("vg1-im", "kv1087"), "samfunnsfag": ("10", "kv1151"),
                    "engelsk": ("vg1-yf", "kv1034"), "matematikk": ("8", "kv1027"),
                    "INF01-03": ("it2", "kv978")}
        for subject, (stage, key) in examples.items():
            result = curriculum.subject_route(self.portal, subject, stage, "2026-09-15")
            self.assertTrue(result["url"].endswith("/" + key))
        routes = json.loads(curriculum.NORWAY.read_text(encoding="utf-8"))["plans"]
        for course in routes:
            visited = set()
            for stage in course["stages"]:
                result = curriculum.subject_route(self.portal, course["subject"], stage, course["from"])
                self.assertEqual(result["code"], course["code"])
                self.assertNotIn(result["url"], visited)
                visited.add(result["url"])


class AdaptivePractice(unittest.TestCase):
    def setUp(self):
        self.example = SKILL / "assets/research/practice.json"
        self.plan = practice.validate(practice.read_json(self.example))
        self.history = empty_history(self.plan)

    def attempt(self, item, mode="independent", outcome="correct"):
        row = {"date": "2026-09-15", "item": item, "mode": mode, "outcome": outcome}
        if outcome != "correct":
            row.update(observation="Private note", next_check="Private reminder")
        self.history["attempts"].append(row)

    def choose(self, day="2026-09-15"):
        return next_question(self.plan, self.history, day)

    def test_prerequisite_first_then_transfer_then_pause(self):
        for key in ("R1", "A1", "A2", "T1"):
            self.assertEqual(self.choose()["item"], key)
            self.attempt(key)
        self.assertEqual(self.choose(), {"status": "pause", "suggested_date": "2026-09-16"})
        self.assertEqual(self.choose("2026-09-16")["reason"], "spaced_review")

    def test_partial_answer_and_help_differ_from_independent_work(self):
        self.attempt("A1", "helped")
        self.assertEqual(self.choose()["reason"], "try_independently")
        self.attempt("R1", "independent", "partial")
        self.assertEqual((self.choose()["reason"], self.choose()["item"]), ("retry", "R1"))
        self.assertEqual(set(self.choose()), {"prompt", "status", "reason", "item"})
        self.assertNotIn("Private", json.dumps(self.choose()))
        self.attempt("R1")
        self.assertEqual(self.choose()["item"], "A1")
        self.attempt("A1")
        self.assertEqual(self.choose()["item"], "A2")

    def test_unresolved_dependency_never_releases_its_followup(self):
        self.plan["items"] = [i for i in self.plan["items"] if i["objective"] != "Population"]
        self.history = empty_history(self.plan)
        self.assertEqual(self.choose(), {"status": "check_prerequisites"})

    def test_cli_uses_existing_log_and_has_no_side_effects(self):
        history = self.example.with_name("attempts.json")
        before = history.read_bytes()
        result = subprocess.run([sys.executable, "-S", "-B", SKILL / "scripts/practice.py",
                                 self.example, "--next", history, "--as-of", "2026-09-15"],
                                check=True, capture_output=True)
        self.assertEqual(history.read_bytes(), before)
        self.assertEqual(json.loads(result.stdout)["item"], "A1")
        edited = deepcopy(self.plan)
        edited["items"][0]["answer"] = "other"
        with self.assertRaises(ValueError):
            next_question(edited, json.loads(before), "2026-09-15")
