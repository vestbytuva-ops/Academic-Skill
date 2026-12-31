"""Test meaningful limits of local writing comparisons, including output minimization."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

SKILL = Path(__file__).resolve().parents[1] / "skills/academic-skill"
with patch.object(sys, "path", [str(SKILL / "scripts"), *sys.path]):
    import learning_profile
    import voice_review


class VoiceReview(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((SKILL / "assets/voice-example.json").read_text(encoding="utf-8"))

    def test_exclude_other_roles_genres_languages_and_near_duplicate_sentences(self):
        original = self.data["samples"][0]
        self.data["samples"].extend([{**original, "role": "quote"}, {**original, "language": "nn"},
                                     {**original, "role": "model"},
                                     {**original, "sentences": ["VI TELTE STOLENE!", "Én var fortsatt tom?"]}])
        output = voice_review.review(self.data)
        self.assertEqual([row["sample"] for row in output["samples"]], [1, 2])
        self.assertEqual([row["reason"] for row in output["skipped"]], [
            "other_role", "other_scope", "other_role", "other_scope", "other_role", "duplicate"])
        self.assertEqual(output["samples_using_opening"], [2, 1])
        self.assertEqual(output["draft"]["sentences"], 2)
        self.assertEqual(output["revision"]["sentences"], 3)
        self.assertEqual(output["protected_changes"], [])
        self.assertLess(output["revision"]["median_words"], output["draft"]["median_words"])

    def test_openings_are_token_based_and_absent_evidence_remains_absent(self):
        self.data["samples"] = []
        self.data["revision"] = ["Vinden stilnet.", "Vi telte igjen.", "12 av 18 vet ikke."]
        self.data["openings"] = ["Vi", "vi telte", "STILNET"]
        result = voice_review.review(self.data)
        self.assertEqual(result["samples_using_opening"], [0, 0, 0])
        self.assertEqual(result["revision"]["opening_counts"], [1, 1, 0])
        self.assertTrue(result["manual_review"])

    def test_numbers_and_lost_negation_without_text_leak(self):
        self.data["revision"] = ["112 av 18 svarte.", "Vi vet hvorfor resten ventet."]
        result = voice_review.review(self.data)
        self.assertEqual(result["protected_changes"], [
            {"item": 1, "before": 1, "after": 0}, {"item": 2, "before": 1, "after": 0}])
        self.assertNotIn("ventet", json.dumps(result))

    def test_bad_role_or_nonexistent_protected_phrase(self):
        for key, val in (("draft", []), ("openings", ["vi", "Vi!"]), ("protected", ["missing"])):
            with self.assertRaises(ValueError):
                voice_review.review({**self.data, key: val})
        self.data["samples"][0]["role"] = "unknown"
        with self.assertRaises(ValueError):
            voice_review.review(self.data)

    def test_cli_does_not_echo_errors_or_prose(self):
        for status in (0, 1, 2):
            data = deepcopy(self.data)
            data["revision"].append("Confidential writing.")
            if status:
                data["revision"] = data["revision"][-1:]
            if status == 2:
                data["unexpected"] = True
            run = subprocess.run([sys.executable, "-S", "-B", voice_review.__file__],
                                 input=json.dumps(data).encode(), capture_output=True, timeout=20)
            self.assertEqual(run.returncode, status, run.stderr)
            self.assertNotIn(b"Confidential", run.stdout + run.stderr)
            if status < 2:
                self.assertTrue(json.loads(run.stdout)["manual_review"])


class Progress(unittest.TestCase):
    def test_scope_different_dates_multiple_attempts_and_inactive_profile(self):
        def attempt(date, result, subject="fysikk"):
            return dict(kind="practice", language="nb", genre="rapport", subject=subject, date=date,
                        goal="Forklare avvik", note="Første observasjon.", outcome=result,
                        next="Begrunn et avvik fra en ny måling.")

        data = learning_profile.validate({
            "format": "academic-profile/1", "revision": 4, "enabled": True,
            "entries": {"a": attempt("2026-09-10", "helped"), "b": attempt("2026-09-12", "independent"),
                        "c": attempt("2026-09-12", "helped"), "d": attempt("2026-10-01", "retry", "kjemi")}})
        original = deepcopy(data)
        result = learning_profile.progress(data, "nb", "rapport", "fysikk")
        only, = result["goals"]
        self.assertEqual((only["days"], only["days_with_independent_attempt"]), (2, 1))
        self.assertEqual(only["latest_date"], "2026-09-12")
        self.assertEqual([item["id"] for item in only["latest_observations"]], ["b", "c"])
        self.assertEqual(data, original)
        data["enabled"] = False
        self.assertEqual(learning_profile.progress(data, "nb", "rapport", "fysikk"),
                         {"status": "inactive", "goals": []})

    def test_preview_checks_file_size_before_requesting_approval(self):
        path = Path("new.json")
        example = dict(kind="voice", language="nb", genre="rapport", subject="*",
                       note="Vis observasjonen.", basis="stated")
        with patch.object(learning_profile, "MAX_SIZE", 20), self.assertRaises(ValueError):
            learning_profile.preview(path, None, dict(action="put", id="sample", entry=example))
