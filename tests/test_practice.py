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

class PracticeFiles(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.plan = practice.read_json(EXAMPLE)
        self.source = self.root / "plan.json"
        self.dest = self.root / "output"

    def export(self, *options, libraries=False):
        self.source.write_text(json.dumps(self.plan, ensure_ascii=False), encoding="utf-8")
        return execute(self.root, self.source, "--export", self.dest, *options, libraries=libraries)

    def test_questions_only_by_default_and_no_overwriting(self):
        result = self.export()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["files"], ["questions.md"])
        source = self.dest / "questions.md"
        sheet = source.read_text(encoding="utf-8")
        self.assertEqual(sheet.count("## "), 5)
        self.assertNotIn("Two thirds of respondents", sheet)
        self.assertNotIn("answer key", sheet.casefold())
        self.assertNotIn("Circle the group", sheet)
        self.assertEqual(self.export("--key").returncode, 2)
        self.assertEqual(sheet, source.read_text(encoding="utf-8"))
        self.assertFalse((self.dest / "answers.md").exists())

    def test_key_preserves_uncertainty_evidence_prerequisites_and_alternatives(self):
        self.plan["sources"][1]["locator"] = "https://example.org/flow?a=3&utm_source=chatgpt.com#fig"
        self.assertEqual(self.export("--key").returncode, 0)
        key = (self.dest / "answers.md").read_text(encoding="utf-8")
        for token in ["Table 1", "Prerequisites", "Two thirds", "66.7%", "−1.5", "2/3", "Unresolved",
                      "A paired tally", "https://example.org/flow?a=3", "Classroom exercise"]:
            self.assertIn(token, key)
        self.assertNotIn("utm_source", key)
        self.assertNotIn("**Answer**", key.split("## U1")[-1])

    def test_localized_export_escapes_embedded_markup(self):
        self.plan.update(language="nn-NO", title="Eit døme")
        self.plan["items"][0]["prompt"] = "Kva tyder <x>?\n![x](https://example.org/image)"
        self.assertEqual(self.export("--key").returncode, 0)
        sheet = (self.dest / "questions.md").read_text(encoding="utf-8")
        self.assertIn("Oppgåver", sheet)
        self.assertIn("&lt;x&gt;", sheet)
        self.assertNotIn("![x]", sheet)
        self.assertIn("Uavklart", (self.dest / "answers.md").read_text(encoding="utf-8"))

    def test_other_languages_use_the_explicit_export_labels_without_losing_text(self):
        self.plan["language"] = "ja"
        self.assertEqual(self.export().returncode, 2)
        self.assertFalse(self.dest.exists())
        self.plan["labels"] = dict.fromkeys(practice.LABEL_NAMES, "項目")
        self.plan["labels"].update(questions="問題", key="解答")
        self.assertEqual(self.export("--key").returncode, 0)
        self.assertIn("解答", (self.dest / "answers.md").read_text(encoding="utf-8"))

    def test_interactive_questions_cannot_accidentally_enable_an_answer_export(self):
        result = execute(self.root, EXAMPLE, "--ask", "A2", "--key")
        self.assertEqual(result.returncode, 2)
        self.assertFalse(result.stdout)
