"""Outcome evaluation tests never contact a provider or inspect a signed-in client."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from tools import outcomes


class OutcomeCases(unittest.TestCase):
    def test_blind_packet_draws_from_both_existing_collections(self):
        cases = outcomes.cases()
        self.assertEqual({item["source"] for item in cases.values()}, {"evals", "explicit", "selection"})
        packet = outcomes.packet(cases)
        self.assertEqual(len(packet["cases"]), 12)
        self.assertTrue(all(set(item) == {"id", "prompt"} for item in packet["cases"]))
        self.assertEqual(packet["prompt_sha256"], outcomes.digest(packet["cases"]))
        self.assertNotIn("in_evidence", json.dumps(packet))
        packet["cases"][0]["prompt"] += "extra"
        self.assertNotEqual(packet["prompt_sha256"], outcomes.digest(packet["cases"]))

    def test_invalid_ids_dangling_prompts_and_mismatched_attachments_fail_closed(self):
        item = outcomes.read(outcomes.SUITE)[0]
        for rows in ([], [item] * 2, [dict(item, number=0)], [dict(item, number=True)],
                     [dict(item, source="other")], [dict(item, number=65)], [dict(item, criteria={})],
                     [dict(item, id=f"item{i}") for i in range(13)]):
            with self.assertRaises(ValueError):
                outcomes.cases(rows)

    def test_command_runs_offline_from_another_directory_and_preserves_files(self):
        with TemporaryDirectory() as scratch:
            command = [sys.executable, "-S", "-B", str(outcomes.ROOT / "tools/outcomes.py"), "packet.json"]
            subprocess.run(command, cwd=scratch, capture_output=True, check=True)
            packet = Path(scratch) / "packet.json"
            expected = outcomes.packet(outcomes.cases())
            self.assertEqual(outcomes.read(packet), expected)
            self.assertEqual(subprocess.run(command, cwd=scratch, capture_output=True).returncode, 2)
            self.assertEqual(outcomes.read(packet), expected)

class ReviewDecisions(unittest.TestCase):
    def setUp(self):
        self.catalog = outcomes.cases()
        self.answers = dict.fromkeys(self.catalog, "Synthetic answer")
        self.review = outcomes.review_form(self.catalog, self.answers)
        for record in self.review["items"].values():
            record["decisions"] = dict.fromkeys(record["decisions"], True)
            record["reason"] = "Example only. Observations go here."

    def score(self):
        return outcomes.score(self.catalog, self.answers, self.review)

    def test_one_unmet_requirement_fails_the_case_without_losing_other_information(self):
        self.review["items"]["research"]["decisions"]["identity"] = False
        result = self.score()
        self.assertEqual(result["cases_passed"], 10)
        self.assertFalse(result["results"]["office"]["passed"])
        self.assertEqual(result["criteria_total"] - result["criteria_met"], 1)
        self.assertEqual(result["results"]["research"]["failed"], ["identity"])

    def test_limits_apply_even_when_reviewer_awards_every_point(self):
        self.answers["literature"] = "word " * 65
        self.answers["evaluation"] = "word " * 90
        self.review["answers_sha256"] = outcomes.digest(self.answers)
        result = self.score()
        self.assertFalse(result["results"]["literature"]["passed"])
        self.assertTrue(result["results"]["evaluation"]["passed"])

    def test_reviews_cannot_silently_move_to_new_output_criteria_or_prompts(self):
        for field in ("prompt_sha256", "criteria_sha256", "answers_sha256"):
            before = self.review[field]
            self.review[field] = "mismatch"
            with self.assertRaisesRegex(ValueError, field):
                self.score()
            self.review[field] = before

    def test_incomplete_unknown_and_duplicate_ratings_are_errors(self):
        item = self.review["items"]["ambiguous"]
        for marks in ({}, {"clarify": 1}, {"clarify": None}, {"clarify": True, "bonus": True}):
            item["decisions"] = marks
            with self.assertRaises(ValueError):
                self.score()
        item.update(decisions={"clarify": False}, reason=" ")
        with self.assertRaises(ValueError):
            self.score()
        with self.assertRaises(ValueError):
            outcomes.unique_fields([("x", True), ("x", False)])
        self.answers.pop("blank")
        with self.assertRaises(ValueError):
            outcomes.review_form(self.catalog, self.answers)

    def test_an_office_claim_alone_cannot_pass_the_file_requirement(self):
        evidence = {
            "measurements.docx": {"checks": {"editable_text": True, "observed_summary_numbers": True},
                                  "sha256": "a" * 64},
            "measurements.xlsx": {"checks": {"measurements": True, "average_cache": True, "count_cache": True,
                                             "linked_chart": True}, "sha256": "b" * 64}
        }
        score = outcomes.score(self.catalog, self.answers, self.review, evidence)
        self.assertTrue(score["results"]["office"]["passed"])
        evidence["measurements.xlsx"]["checks"]["count_cache"] = False
        self.assertFalse(outcomes.validate_artifacts(evidence))
        del evidence["measurements.docx"]
        with self.assertRaises(ValueError):
            outcomes.validate_artifacts(evidence)

class PairedRun(unittest.TestCase):
    def setUp(self):
        from tools import compare_outcomes
        self.runner = compare_outcomes
        scratch = TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        arm = {"host": "Local", "model": "Example", "version": "1", "tools": "Text only"}
        self.conditions = {"arms": {"control": arm, "guided": dict(arm)}, "date": "2026-12-31",
                           "attempts_per_case": 1, "external_paid_calls": 0, "reviewer": "Manual",
                           "limitations": "Synthetic", "skill_commit": "a" * 40, "skill_zip_sha256": "b" * 64}

    def test_rejects_unequal_conditions_or_unbounded_run(self):
        self.conditions["arms"]["guided"]["model"] = "Different"
        outcomes.save(self.root / "conditions.json", self.conditions)
        with self.assertRaisesRegex(ValueError, "must match"):
            self.runner.compare(self.root)
        self.conditions["external_paid_calls"] = 5
        (self.root / "conditions.json").write_text(json.dumps(self.conditions), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "zero external"):
            self.runner.compare(self.root)

    def test_reports_losses_as_well_as_gains_and_labels_replays(self):
        outcomes.save(self.root / "conditions.json", self.conditions)
        for name in self.runner.ARMS:
            folder = self.root / name
            folder.mkdir()
            answers = dict.fromkeys(outcomes.cases(), "Synthetic")
            review = outcomes.review_form(outcomes.cases(), answers)
            for item in review["items"].values():
                item["decisions"] = dict.fromkeys(item["decisions"], True)
                item["reason"] = "Example"
            key, criterion = ("citation", "labels") if name == "control" else ("oral", "turn")
            review["items"][key]["decisions"][criterion] = False
            outcomes.save(folder / "answers.json", answers)
            outcomes.save(folder / "review.json", review)
            outcomes.save(folder / "inspection.json", self.runner.office_trial.inspect(folder))
        result = self.runner.compare(self.root)
        self.assertEqual(result["changes"]["citation"]["gained"], ["labels"])
        self.assertEqual(result["changes"]["oral"]["case_delta"], -1)
        self.assertEqual(result["scores"]["control"]["cases_passed"], 10)
        self.assertEqual(self.runner.compare(self.root, replay=True)["evidence"], "recorded inspection")

class RecordedOutcomes(unittest.TestCase):
    def test_windows_trial_replays_without_office_network_or_private_data(self):
        from tools import compare_outcomes
        root = outcomes.SUITE.parent / "codex-windows"
        result = compare_outcomes.compare(root, replay=True)
        for label, score in result["scores"].items():
            self.assertEqual(score["cases_passed"], 12)
            self.assertEqual(score["criteria_met"], 31)
            texts = outcomes.read(root / label / "answers.json")
            self.assertNotRegex(json.dumps(texts), r"(?i)users\\|/home/|@|https?://")
        self.assertFalse(any(row["case_delta"] for row in result["changes"].values()))

    def test_public_report_matches_both_ratings_and_the_frozen_skill_revision(self):
        from tools import compare_outcomes
        root = outcomes.SUITE.parent / "codex-windows"
        result = compare_outcomes.compare(root, replay=True)
        doc = (outcomes.ROOT / "docs/Outcomes.md").read_text(encoding="utf-8")
        self.assertIn("/tree/" + outcomes.read(root / "conditions.json")["skill_commit"], doc)
        for data in result["scores"].values():
            self.assertIn(f"{data['criteria_met']} of {data['criteria_total']} reviewed criteria", doc)
            self.assertIn(f"{data['cases_passed']} of {data['cases_total']} case checks", doc)
        examples = [line[2:] for line in doc.splitlines() if line.startswith("> ")]
        self.assertEqual(len(examples), 2)
        self.assertLess(len(examples[0].split()), len(examples[1].split()))
        self.assertLessEqual(len(examples[1].split()), outcomes.cases()["evaluation"]["controls"]["max_words"])
