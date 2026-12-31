"""Review evidence for a criterion without inferring grades or exposing drafts."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import subprocess
import unittest
from unittest.mock import patch

SKILL = Path(__file__).resolve().parents[1] / "skills/academic-skill"
with patch.object(sys, "path", [str(SKILL / "scripts"), *sys.path]):
    from innleveringsfil import Manuscript, markdown
    from innleveringsrapport import render
    from sjekk_innlevering import audit, revision


def document(value):
    blocks, gaps = markdown(value.splitlines())
    return Manuscript("md", tuple(blocks), tuple(gaps))


class CriterionReview(unittest.TestCase):
    def setUp(self):
        self.draft = document("A private interpretation.\nThe bell repeats.\nA warning returns.")
        self.item = {"id": "A", "requirement": "Analyse voice", "status": "met",
                     "basis": {"origin": "teacher", "locator": "Private brief, item 3",
                               "observable": "Connect a sound to the narrator's fear."},
                     "location": "L2", "quote": "The bell repeats.", "reason": "Private reading"}
        self.plan = {"criteria": [self.item]}

    def test_provenance_remains_separate_from_the_judgment(self):
        out = audit(self.draft, self.plan)
        self.assertEqual(out["criteria"]["A"]["origin"], "teacher")
        self.assertEqual(out["criteria"]["A"]["status"], "met")
        self.assertNotIn("Private", json.dumps(out))
        self.assertNotIn("bell", json.dumps(out))
        self.assertNotIn("grade", out)
        self.item["basis"] = {"origin": "advice", "observable": "Trace a motif."}
        self.assertEqual(audit(self.draft, self.plan)["criteria"]["A"]["origin"], "advice")

    def test_unsupported_judgments_remain_visible_and_require_review(self):
        for field, code in [("quote", "criterion_anchor"), ("reason", "criterion_reason")]:
            plan = deepcopy(self.plan)
            del plan["criteria"][0][field]
            out = audit(self.draft, plan)
            self.assertEqual(out["criteria"]["A"]["recorded"], "met")
            self.assertEqual(out["criteria"]["A"]["status"], "unknown")
            self.assertIn(code, [entry["code"] for entry in out["review"]])
            for lang in ("nb", "en"):
                self.assertNotIn("Private", render(out, lang))

    def test_criteria_require_observables_and_attribution(self):
        for change in ({"origin": "algorithm"}, {"locator": " "}, {"observable": ""}, {"grade": "A"}):
            trial = deepcopy(self.plan)
            trial["criteria"][0]["basis"].update(change)
            with self.subTest(change=change), self.assertRaises(ValueError):
                audit(self.draft, trial)
        self.item["basis"]["origin"] = "official"
        del self.item["basis"]["locator"]
        with self.assertRaises(ValueError):
            audit(self.draft, self.plan)

    def test_unlocated_reasoning_is_not_fixed_by_more_evidence(self):
        self.item["basis"]["requires"] = ["evidence", "reasoning"]
        self.item["steps"] = [{"role": "evidence", "location": "L2", "quote": "bell repeats"}] * 2
        out = audit(self.draft, self.plan)
        self.assertEqual(out["criteria"]["A"]["unlocated"], ["reasoning"])
        self.assertEqual(out["criteria"]["A"]["status"], "unknown")
        self.item["steps"].append({"role": "reasoning", "location": "L3", "quote": "A warning returns."})
        revised = audit(self.draft, self.plan)
        self.assertEqual(revised["criteria"]["A"]["status"], "met")
        self.assertNotIn("warning", json.dumps(revised))
        self.item["steps"][-1]["location"] = "L1"
        moved = audit(self.draft, self.plan)
        self.assertEqual(moved["criteria"]["A"]["status"], "unknown")
        self.assertIn("criterion_move", [r["code"] for r in moved["review"]])
        self.assertNotIn("Private", render(moved, "en"))

    def test_proofs_need_only_the_roles_actually_requested(self):
        self.item["basis"]["requires"] = ["verification"]
        self.item["steps"] = [{"role": "verification", "quote": "A warning returns.", "location": "L3"}]
        self.assertFalse(audit(self.draft, self.plan)["review"])
        for invalid in (["reasoning", "reasoning"], ["score"], "evidence"):
            self.item["basis"]["requires"] = invalid
            with self.assertRaises(ValueError):
                audit(self.draft, self.plan)

    def test_steps_cannot_be_silently_ignored_by_an_older_style_checklist(self):
        del self.item["basis"]
        self.item["steps"] = []
        with self.assertRaises(ValueError):
            audit(self.draft, self.plan)

    def test_revision_separates_changed_evidence_and_changed_expectations(self):
        original = audit(self.draft, self.plan)
        plan = deepcopy(self.plan)
        plan["criteria"][0]["quote"] = "bell repeats"
        revised = audit(self.draft, plan)
        delta = revision(original, self.plan, revised, plan)
        self.assertEqual(delta["changed"][0]["change"], "review_again")
        plan["criteria"][0]["basis"]["observable"] = "New private target"
        plan["criteria"].append({"id": "B", "requirement": "Explain intent."})
        revised = audit(self.draft, plan)
        delta = revision(original, self.plan, revised, plan)
        self.assertEqual(delta["changed"], [{"id": "A", "change": "different_requirement"}])
        self.assertEqual(delta["added"], ["B"])
        self.assertEqual(revision(revised, plan, original, self.plan)["removed"], ["B"])
        self.assertNotIn("private", json.dumps(delta).lower())

    def test_revision_rechecks_a_stale_quote_even_if_the_assessor_reuses_the_plan(self):
        original = audit(self.draft, self.plan)
        revised = audit(document("A different opening.\nA clock."), self.plan)
        delta = revision(original, self.plan, revised, self.plan)
        self.assertEqual(delta["changed"][0]["to"], "unknown")
        self.assertFalse(revision(original, self.plan, original, self.plan)["changed"])

    def test_inapplicable_tasks_have_no_missing_steps(self):
        self.item.update(status="not_applicable", reason="No interview")
        del self.item["quote"], self.item["location"]
        self.item["basis"]["requires"] = ["evidence"]
        self.assertFalse(audit(self.draft, self.plan)["review"])

    def test_pilot_revision_changes_the_conclusion_and_keeps_valid_evidence_links(self):
        folder = SKILL / "assets/reasoning"
        cmd = [sys.executable, "-S", str(SKILL / "scripts/sjekk_innlevering.py"),
               str(folder / "pilot-after.md"), "--requirements", str(folder / "pilot-after.json"),
               "--previous", str(folder / "pilot-before.md"), str(folder / "pilot-before.json"), "--complete"]
        result = json.loads(subprocess.check_output(cmd))
        self.assertEqual(result["review"], [])
        changes = {r["id"]: (r["from"], r["to"]) for r in result["revision"]["changed"]}
        self.assertEqual(changes, {"Measure": ("partial", "met"), "Decision": ("missing", "met")})
        self.assertTrue(all(not v["unlocated"] for v in result["criteria"].values()))
        self.assertNotIn("volunteers", json.dumps(result))
        response = (folder / "pilot-after.md").read_text(encoding="utf-8")
        self.assertIn(f"{round(100 * (20/30 - 30/60))} percentage points", response)
        self.assertLess(20, 30)
