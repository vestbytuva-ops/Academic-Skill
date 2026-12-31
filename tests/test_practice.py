"""Practice checks use synthetic notes and verify the actual learner-facing CLI."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

SKILL = Path(__file__).resolve().parents[1] / "skills/academic-skill"
SCRIPTS = SKILL / "scripts"
EXAMPLE = SKILL / "assets/research/practice.json"
with patch.object(sys, "path", [str(SCRIPTS), *sys.path]):
    import practice


def execute(root, plan, *args, libraries=False):
    return subprocess.run([sys.executable, "-B", "-X", "utf8", *([] if libraries else ["-S"]),
                           SCRIPTS / "practice.py", plan, *args], capture_output=True, cwd=root,
                          text=True, encoding="utf-8", timeout=40)


class Practice(unittest.TestCase):
    def setUp(self):
        self.plan = practice.validate(practice.read_json(EXAMPLE))

    def test_learner_sees_one_prompt_or_hint_and_no_other_content_or_state(self):
        with TemporaryDirectory() as tmp:
            first, _, third = self.plan["items"][:3]
            for options, expected in [((), first["prompt"]), (("--ask", "A2"), third["prompt"]),
                                      (("--hint", "A2"), third["hint"])]:
                run = execute(tmp, EXAMPLE, *options)
                self.assertEqual(run.returncode, 0, run.stderr)
                self.assertEqual(run.stdout, expected + "\n")
                self.assertEqual(run.stderr, "")
            self.assertEqual(list(Path(tmp).iterdir()), [])

    def test_only_requested_solutions_reveal_alternatives_and_exact_source_locations(self):
        with TemporaryDirectory() as tmp:
            item = json.loads(execute(tmp, EXAMPLE, "--answer", "A1").stdout)
            self.assertIn("2/3", item["alternatives"])
            self.assertIn("24/36", item["alternatives"])
            self.assertIn("Figure 1", item["evidence"][0])
            self.assertNotIn("90 seconds", str(item))
            unknown = json.loads(execute(tmp, EXAMPLE, "--answer", "U1").stdout)
            self.assertEqual(set(unknown), {"status", "reason", "evidence"})
            self.assertEqual(unknown["status"], "unresolved")

    def test_language_is_not_inferred_from_the_machine_or_the_source(self):
        for lang, prompt in [("nb", "Kven var med?"), ("ja", "だれが参加しましたか？"),
                             ("ar", "من شارك؟"), ("de", "Wer nahm teil?")]:
            self.plan.update(language=lang)
            self.plan["items"][0]["prompt"] = prompt
            self.assertEqual(practice.one(practice.validate(self.plan)), prompt)

    def test_ambiguous_keys_unresolved_guesses_and_untraceable_tasks_fail(self):
        for i, change in [(0, {"alternatives": ["Same", " same "]}), (4, {"answer": "12"}),
                          (2, {"steps": []}), (2, {"objective": "invented"}), (3, {"evidence": []}),
                          (1, {"id": "r1"}), (2, {"evidence": ["Guess"]}), (3, {"status": "probably"}),
                          (0, {"prompt": "  "}), (0, {"hint": "bad\x00value"})]:
            with self.subTest(edit=change), self.assertRaises(ValueError):
                plan = deepcopy(self.plan)
                plan["items"][i].update(change)
                practice.validate(plan)

    def test_duplicate_prompt_detection_survives_accents_and_spacing(self):
        self.plan["items"][0]["prompt"] = "Quel élève ?"
        self.plan["items"][1]["prompt"] = " QUEL\te\u0301lève？"
        with self.assertRaisesRegex(ValueError, "duplicate prompt"):
            practice.validate(self.plan)

    def test_requirements_must_have_a_source_and_cannot_form_a_cycle(self):
        for edit in [{"basis": "NoRubric"}, {"requires": ["Inference"]}, {"requires": ["Population"]}]:
            with self.subTest(edit=edit), self.assertRaises(ValueError):
                trial = deepcopy(self.plan)
                trial["objectives"][0].update(edit)
                practice.validate(trial)

    def test_invalid_input_never_echoes_a_private_note_or_generates_a_partial_answer(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "plan.json"
            path.write_text('{"secret note":5,"secret note":6}', encoding="utf-8")
            for options in [(), ("--ask", "R1", "--answer", "A1")]:
                run = execute(tmp, path, *options)
                self.assertEqual(run.returncode, 2)
                self.assertNotIn("secret note", run.stderr)
                self.assertFalse(run.stdout)
