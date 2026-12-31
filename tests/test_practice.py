"""Practice checks use synthetic notes and verify the actual learner-facing CLI."""
from copy import deepcopy
import csv
from io import StringIO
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

    def test_cards_round_trip_under_the_actual_separator_rules_without_unresolved_items(self):
        self.plan["items"][0].update(prompt='Hva betyr "måling", her?\tPrøv.\n説明', answer='Det er "tid", i minutt.')
        result = self.export("--cards")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["omitted_unresolved"], 1)
        self.assertFalse((self.dest / "answers.md").exists())
        raw = (self.dest / "anki.csv").read_text(encoding="utf-8")
        self.assertEqual(raw.splitlines()[:4], ["#separator:Comma", "#html:false", "#tags column:4",
                                             "#columns:ID,Front,Back,Tags"])
        anki = list(csv.reader(StringIO(raw.split("\n", 4)[4]), strict=True))
        quizlet = [line.split("\t") for line in (self.dest / "quizlet.tsv").read_text(encoding="utf-8").splitlines()]
        self.assertEqual(len(anki), len(quizlet))
        self.assertEqual(len(anki), 4)
        self.assertEqual(anki[0][1], 'Hva betyr "måling", her? Prøv. 説明')
        self.assertIn('Det er "tid", i minutt.', anki[0][2])
        self.assertIn("Figure 1", anki[1][2])
        self.assertIn("requires::Population", anki[2][3])
        self.assertNotIn("Routes/U1", raw)
        self.assertIn("−1.5", anki[2][2])
        for (uid, front, back, tags), pair in zip(anki, quizlet, strict=True):
            self.assertEqual(pair, [front, back + " [" + uid + "]"])
            self.assertTrue(tags.startswith("Routes "))

    def test_ids_survive_reordering_and_content_edits_and_leading_operators_stay_text(self):
        self.plan["items"].reverse()
        self.plan["items"][-1].update(prompt="  =3 + 2", answer="-2")
        self.assertEqual(self.export("--cards").returncode, 0)
        row = (self.dest / "quizlet.tsv").read_text(encoding="utf-8").splitlines()[-1]
        front, back = row.split("\t")
        self.assertEqual(front, "[Routes/R1] =3 + 2")
        self.assertTrue(back.startswith("[Routes/R1] -2"))
        self.assertTrue(back.endswith("[Routes/R1]"))

    def test_no_import_file_or_partial_folder_for_an_unresolved_only_pack(self):
        self.plan["items"] = self.plan["items"][-1:]
        self.assertEqual(self.export("--cards").returncode, 2)
        self.assertFalse(self.dest.exists())
        self.assertEqual(self.export("--key").returncode, 0)

    def test_a4_pdfs_are_separate_readable_views_with_unicode_and_no_hint_leaks(self):
        from pypdf import PdfReader
        self.plan.update(language="nb-NO", title="Reisetid i Åsen & Ørsta")
        self.plan["items"][0]["prompt"] = 'Kva tyder <img src="file:///example.jpg"> her?'
        result = self.export("--pdf", "--key", libraries=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["files"], ["answers.md", "answers.pdf", "questions.md", "questions.pdf"])

        def extract(filename):
            pdf = PdfReader(self.dest / filename)
            self.assertEqual(pdf.metadata.author, "Academic Skill")
            for page in pdf.pages:
                self.assertAlmostEqual(float(page.mediabox.width), 595.28, places=1)
                self.assertAlmostEqual(float(page.mediabox.height), 841.89, places=1)
            return " ".join(" ".join(page.extract_text() for page in pdf.pages).split())

        q, a = extract("questions.pdf"), extract("answers.pdf")
        for token in ["Åsen & Ørsta", "Oppgaver", '<img src="file:///example.jpg">', "A2", "U1"]:
            self.assertIn(token, q)
        for token in ["−1.5", "2/3", "Uavklart", "Fasit", "Figure 1", "90 seconds", "Table 1"]:
            self.assertIn(token, a)
            self.assertNotIn(token, q)
        self.assertNotIn("Circle the group", q)

    def test_pdf_questions_never_load_the_key_even_when_answer_fonts_are_missing(self):
        self.plan["items"][0]["answer"] = "全員"
        failed = self.export("--pdf", "--key", libraries=True)
        self.assertEqual(failed.returncode, 2)
        self.assertIn("font", failed.stderr)
        self.assertNotIn("全員", failed.stderr)
        self.assertFalse(self.dest.exists())
        run = self.export("--pdf", libraries=True)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(json.loads(run.stdout)["files"], ["questions.md", "questions.pdf"])

    def test_missing_print_dependency_explains_the_markdown_path_without_writing(self):
        run = self.export("--pdf")
        self.assertEqual(run.returncode, 2)
        self.assertIn("ReportLab", run.stderr)
        self.assertIn("Markdown", run.stderr)
        self.assertFalse(self.dest.exists())

    def test_long_printed_solutions_wrap_and_keep_the_last_locator(self):
        from pypdf import PdfReader
        self.plan["items"][0]["steps"] = ["A passage. " * 600 + "Last worked step."]
        result = self.export("--pdf", "--key", libraries=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        pdf = PdfReader(self.dest / "answers.pdf")
        self.assertGreater(len(pdf.pages), 3)
        rows = " ".join(" ".join(p.extract_text() for p in pdf.pages).split())
        self.assertIn("Last worked step.", rows)
        self.assertIn("Table 1 and note", rows)

    def test_sample_fits_one_question_page_and_keeps_each_short_solution_with_its_sources(self):
        from pypdf import PdfReader
        run = self.export("--pdf", "--key", libraries=True)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(len(PdfReader(self.dest / "questions.pdf").pages), 1)
        pages = [" ".join(page.extract_text().split()) for page in PdfReader(self.dest / "answers.pdf").pages]
        self.assertEqual(len(pages), 2)
        self.assertTrue(any("A2 Application" in s and "90 seconds" in s and "Table 1" in s for s in pages))


class PracticeReview(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.history = practice.read_json(EXAMPLE.with_name("attempts.json"))
        self.path = self.root / "observations.json"
        self.dest = self.root / "summary"
        self.plan = practice.read_json(EXAMPLE)

    def review(self, *options):
        self.path.write_text(json.dumps(self.history, ensure_ascii=False), encoding="utf-8")
        return execute(self.root, EXAMPLE, "--review", self.path, "--as-of", "2026-09-15",
                       "--output", self.dest, *options)

    def test_progress_distinguishes_help_and_non_attempts_without_inventing_scores(self):
        run = self.review()
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(json.loads(run.stdout)["files"], ["errors.csv", "progress.json"])
        progress = practice.read_json(self.dest / "progress.json")
        rows = {v["item"]: v for v in progress["items"]}
        self.assertEqual([r["state"] for r in rows.values()],
                         ["independent", "helped", "independent", "unattempted", "unresolved"])
        self.assertEqual([r["outcome"] for r in rows.values()], ["correct", "correct", "partial", None, None])
        self.assertEqual(rows["A1"]["attempts"], 2)
        self.assertEqual(rows["A2"]["requires"], ["Population"])
        self.assertIsNone(rows["T1"]["last_date"])
        self.assertNotIn("score", str(progress))
        self.assertNotIn("24/36", str(progress))
        self.assertEqual(practice.read_json(self.path), self.history)
        self.assertEqual(self.review("--spaced").returncode, 2)
        self.assertFalse((self.dest / "review.csv").exists())

    def test_spaced_plan_uses_observed_dates_and_omits_the_unresolved_item(self):
        run = self.review("--spaced")
        self.assertEqual(run.returncode, 0, run.stderr)
        with (self.dest / "review.csv").open(encoding="utf-8", newline="") as file:
            rows = list(csv.DictReader(file))
        self.assertEqual([(r["item"], r["suggested_date"], r["status"]) for r in rows],
                         [("A1", "2026-09-15", "due"), ("T1", "2026-09-15", "first_try"),
                          ("A2", "2026-09-16", "later"), ("R1", "2026-09-18", "later")])
        self.assertEqual(rows[1]["requires"], "Difference")
        summary = practice.read_json(self.dest / "progress.json")
        self.assertEqual([v["consecutive_independent_success_days"] for v in summary["items"]], [2, 0, 0, 0, 0])

    def test_help_on_a_successful_day_resets_spacing_even_if_the_last_answer_was_independent(self):
        attempts = self.history["attempts"]
        attempts.insert(3, {**attempts[3], "mode": "helped"})
        data = practice.review(self.plan, self.history, "2026-09-16", spaced=True)
        self.assertIn(b'"2026-09-16","due","R1"', data["review.csv"])
        self.assertEqual(json.loads(data["progress.json"])["items"][0]["consecutive_independent_success_days"], 0)

    def test_invalid_history_rejects_unknown_items_repeated_attempts_and_unscored_answers(self):
        for edit in [{"date": "2025-02-29"}, {"date": "20260915"}, {"date": "2026-09-16"},
                     {"item": "U1"}, {"item": "unknown"}, {"observation": ""}, {"next_check": 2},
                     {"mode": "graded"}, {"outcome": "A+"}, {"name": "private"}, {"date": "2026-09-13"}]:
            changed = deepcopy(self.history)
            changed["attempts"][-1].update(edit)
            with self.subTest(edit=edit), self.assertRaises(ValueError):
                practice.review(self.plan, changed, "2026-09-15")
        self.history["attempts"].append(self.history["attempts"][-1])
        self.assertEqual(self.review().returncode, 2)
        self.assertFalse(self.dest.exists())

    def test_template_has_no_observations_and_changed_solutions_require_rechecking(self):
        folder = self.root / "sample"
        run = execute(self.root, EXAMPLE, "--export", folder, "--template")
        self.assertEqual(run.returncode, 0, run.stderr)
        template = practice.read_json(folder / "attempts.json")
        self.assertEqual(template, {**self.history, "attempts": []})
        self.assertEqual(json.loads(run.stdout)["files"], ["attempts.json", "questions.md"])
        self.plan["items"][0]["answer"] = "changed"
        with self.assertRaises(ValueError):
            practice.review(self.plan, self.history, "2026-09-15")
        self.history["pack"] = "Other"
        self.assertEqual(self.review().returncode, 2)
        self.assertFalse(self.dest.exists())

    def test_user_can_remove_a_false_error_and_export_quoted_unicode_without_formulas(self):
        del self.history["attempts"][1]
        self.history["attempts"][-1].update(observation='=f("å",1)\t日', next_check=" +2,\nminus")
        run = self.review()
        self.assertEqual(run.returncode, 0, run.stderr)
        with (self.dest / "errors.csv").open(encoding="utf-8", newline="") as file:
            errors = list(csv.DictReader(file, strict=True))
        self.assertEqual(len(errors), 1)
        self.assertEqual(errors[0]["observation"], '[A2] =f("å",1) 日')
        self.assertEqual(errors[0]["next_check"], "[A2] +2, minus")
        self.assertNotIn("minus", run.stdout)

    def test_private_log_requires_a_complete_review_request_and_never_echoes_input(self):
        for options in [("--review", self.path), ("--ask", "R1", "--spaced"),
                        ("--ask", "R1", "--template"), ("--as-of", "2026-09-15")]:
            run = execute(self.root, EXAMPLE, *options)
            self.assertEqual(run.returncode, 2)
            self.assertFalse(run.stdout)
        self.assertEqual(list(self.root.iterdir()), [])
        self.history["attempts"][0]["private"] = "sensitive record"
        result = self.review("--spaced")
        self.assertEqual(result.returncode, 2)
        self.assertNotIn("sensitive record", result.stderr)
        self.assertFalse(self.dest.exists())
