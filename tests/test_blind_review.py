"""Review forms must separate answer provenance, preserve the evidence and require real decisions."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from tools import blind_review as blind
from tools import outcomes


class BlindReviews(unittest.TestCase):
    def setUp(self):
        self.catalog = blind.cases()
        self.versions = {arm: {k: f"{i} for {k}" for k in self.catalog} for i, arm in enumerate(blind.ARMS)}
        self.blank, self.key = blind.prepare(self.catalog, self.versions)

    def fill(self):
        result = deepcopy(self.blank)
        for row in result["items"].values():
            for item in row["answers"].values():
                item.update(decisions=dict.fromkeys(row["criteria"], True), reason="Evidence in the given answer")
        return result

    def score(self, form):
        return blind.assess(self.catalog, self.versions, self.key, form, "model")

    def test_two_separate_formats_no_identity_or_answer_key_in_prompts(self):
        prompts = outcomes.packet(self.catalog)
        self.assertEqual(len(prompts["cases"]), 8)
        self.assertTrue(all(set(c) == {"id", "prompt"} for c in prompts["cases"]))
        self.assertEqual(set(self.blank), {"format", "items"})
        self.assertEqual(list(self.key["candidate"].values()).count("A"), 4)
        for k, item in self.blank["items"].items():
            self.assertEqual(set(item), {"prompt", "criteria", "answers"})
            self.assertEqual(set(item["answers"]), {"A", "B"})
            self.assertEqual({item["answers"][q]["text"] for q in "AB"},
                             {arm[k] for arm in self.versions.values()})
            self.assertTrue(all(v is None for v in item["answers"]["A"]["decisions"].values()))

    def test_both_gains_and_losses_remain_visible(self):
        form = self.fill()
        for i, name in enumerate(("stemme", "kode")):
            candidate = self.key["candidate"][name]
            letter = candidate if i else ("B" if candidate == "A" else "A")
            marks = form["items"][name]["answers"][letter]["decisions"]
            marks[next(iter(marks))] = False
        scored = self.score(form)
        self.assertEqual(scored["changes"]["stemme"]["gained"], ["scope"])
        self.assertEqual(scored["changes"]["kode"]["lost"], ["counterexample"])
        self.assertEqual(scored["changes"]["kode"]["case_change"], -1)
        for arm in blind.ARMS:
            self.assertEqual(scored["results"][arm]["criteria_met"], 31)
            self.assertEqual(scored["results"][arm]["cases_passed"], 7)

    def test_blank_tampered_and_unexplained_reviews_are_rejected(self):
        with self.assertRaises(ValueError):
            self.score(self.blank)
        for field, value in (("text", "different"), ("reason", ""), ("decisions", {"scope": 1})):
            form = self.fill()
            form["items"]["stemme"]["answers"]["A"][field] = value
            with self.assertRaises(ValueError):
                self.score(form)
        for key in ("prompt", "criteria"):
            form = self.fill()
            form["items"]["kode"][key] = "Edited"
            with self.assertRaises(ValueError):
                self.score(form)
        self.key["candidate"]["kode"] = "B" if self.key["candidate"]["kode"] == "A" else "A"
        with self.assertRaises(ValueError):
            self.score(self.fill())

    def test_word_limits_still_apply_after_full_marks(self):
        self.versions["candidate"]["muntlig"] = "word " * 25
        self.blank, self.key = blind.prepare(self.catalog, self.versions)
        report = self.score(self.fill())["results"]["candidate"]
        self.assertEqual((report["criteria_met"], report["cases_passed"]), (32, 7))
        self.assertEqual(report["results"]["muntlig"]["checks"], {"word_limit": False})

    def test_same_text_gets_same_decisions(self):
        self.versions["candidate"] = self.versions["baseline"]
        self.blank, self.key = blind.prepare(self.catalog, self.versions)
        form = self.fill()
        form["items"]["stemme"]["answers"]["B"]["decisions"]["voice"] = False
        with self.assertRaisesRegex(ValueError, "identical"):
            self.score(form)

    def test_cli_refuses_overwrites_and_runs_offline(self):
        with TemporaryDirectory() as temp:
            folder = Path(temp)
            for arm, replies in self.versions.items():
                outcomes.save(folder / arm, replies)

            def run(*args, code=0):
                instance = subprocess.run([sys.executable, "-B", "-S", blind.__file__, *args], cwd=folder,
                                          capture_output=True, timeout=30)
                self.assertEqual(instance.returncode, code, instance.stderr)
            run("questions", "questions.json")
            run("prepare", *blind.ARMS, "assigned")
            run("prepare", *blind.ARMS, "assigned", code=2)
            self.blank = outcomes.read(folder / "assigned/review.json")
            outcomes.save(folder / "filled.json", self.fill())
            args = ("score", *blind.ARMS, "assigned/key.json", "filled.json", "results.json", "--reviewer", "model")
            run(*args)
            run(*args, code=2)
            report = json.loads((folder / "results.json").read_text(encoding="utf-8"))
            self.assertEqual(report["reviewer_reported_as"], "model")
            self.assertEqual(report["results"]["baseline"]["cases_passed"], len(self.catalog))

    def test_published_pilot_replays_from_unchanged_anonymous_decisions(self):
        folder = blind.CATALOG.parent / "v6-pilot"
        versions = {arm: outcomes.read(folder / (arm + ".json")) for arm in blind.ARMS}
        report = blind.assess(self.catalog, versions, outcomes.read(folder / "key.json"),
                              outcomes.read(folder / "review.json"), "model")
        self.assertEqual(report, outcomes.read(folder / "score.json"))
        self.assertEqual(report["changes"]["muntlig"]["gained"], ["diagnostic"])
        self.assertEqual(report["changes"]["lysbildet"]["lost"], ["visual"])

    def test_reasoning_pilot_replays_the_recorded_model_review_offline(self):
        folder = blind.CATALOG.parent / "reasoning-pilot"
        conditions = outcomes.read(folder / "conditions.json")
        catalog = blind.cases(conditions["suite"])
        self.assertEqual(conditions["prompt_sha256"], outcomes.packet(catalog)["prompt_sha256"])
        self.assertEqual(conditions["attempts_per_case"], 1)
        self.assertEqual(conditions["external_paid_calls"], 0)
        self.assertLessEqual(len(catalog) * len(blind.ARMS), conditions["response_limit"])
        versions = {arm: outcomes.read(folder / (arm + ".json")) for arm in blind.ARMS}
        report = blind.assess(catalog, versions, outcomes.read(folder / "key.json"),
                              outcomes.read(folder / "review.json"), "model")
        self.assertEqual(report, outcomes.read(folder / "score.json"))
        self.assertEqual(report["changes"]["fieldnote"]["lost"], ["boundary"])

    def test_reasoning_cli_is_blind_and_cannot_mix_pilots(self):
        catalog = blind.cases("reasoning")
        self.assertEqual(set(catalog), {"gate", "cohorts", "fieldnote", "parameter"})
        self.assertEqual(len({case["prompt"] for case in catalog.values()}), 4)
        old_prompts = {case["prompt"] for cases in (self.catalog, outcomes.cases()) for case in cases.values()}
        self.assertTrue(old_prompts.isdisjoint(case["prompt"] for case in catalog.values()))

        with TemporaryDirectory() as temp:
            folder = Path(temp)

            def run(*args, suite="reasoning", code=0):
                command = [sys.executable, "-B", "-S", blind.__file__, "--suite", suite, *args]
                result = subprocess.run(command, cwd=folder, capture_output=True, timeout=30)
                self.assertEqual(result.returncode, code, result.stderr)

            run("questions", "questions.json")
            questions = outcomes.read(folder / "questions.json")
            self.assertEqual(questions["cases"], [{"id": k, "prompt": v["prompt"]} for k, v in catalog.items()])
            self.assertEqual(set(questions), {"cases", "prompt_sha256"})
            for arm in blind.ARMS:
                replies = {k: "word " * v["controls"]["max_words"] for k, v in catalog.items()}
                if arm == "candidate":
                    replies["fieldnote"] += "extra"
                outcomes.save(folder / arm, replies)
            run("prepare", *blind.ARMS, "mixed")
            self.blank = outcomes.read(folder / "mixed/review.json")
            self.assertEqual(list(outcomes.read(folder / "mixed/key.json")["candidate"].values()).count("A"), 2)
            outcomes.save(folder / "judged.json", self.fill())
            args = ("score", *blind.ARMS, "mixed/key.json", "judged.json", "report.json", "--reviewer", "other")
            run(*args, suite="transfer", code=2)
            self.assertFalse((folder / "report.json").exists())
            run(*args)
            scores = outcomes.read(folder / "report.json")["results"]
            self.assertEqual(scores["baseline"]["cases_passed"], 4)
            self.assertEqual(scores["candidate"]["criteria_met"], 16)
            self.assertEqual(scores["candidate"]["cases_passed"], 3)
            self.assertFalse(scores["candidate"]["results"]["fieldnote"]["checks"]["word_limit"])
