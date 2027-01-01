"""End-to-end decisions about research follow-ups, with no network access."""

from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

SKILL = Path(__file__).resolve().parents[1] / "skills/academic-skill"
with patch.object(sys, "path", [str(SKILL / "scripts"), *sys.path]):
    from dybdesok import investigate


def search(key, found, *, number=1, purpose="discover", targets=("C",)):
    return {"id": key, "platform": "Web", "query": "private query " + key, "targets": list(targets),
            "purpose": purpose, "round": number, "status": "run", "date": "2026-12-20",
            "filters": "none", "scope": "targeted", "found": found}


def evidence(source, assessment="supports"):
    return {"source": source, "location": "private passage", "assessment": assessment}


def source(key, role="primary", origin="study"):
    return {"id": key, "title": "Private title " + key, "locator": "https://example.org/" + key,
            "access": "excerpt", "role": role, "origins": [origin]}


def ledger():
    return {"question": "Private question", "sources": [source("A"), source("B", "secondary")],
            "claims": [{"id": "C", "text": "Private conclusion", "evidence": [evidence("A"), evidence("B")]}],
            "searches": [search("s1", ["A"]), search("s2", ["B", "A"], number=2, purpose="challenge")]}


class Investigation(unittest.TestCase):
    def setUp(self):
        self.data = ledger()

    def test_previous_transcript_is_validated_without_current_file_bindings(self):
        item = self.data["claims"][0]["evidence"][0]
        item.update(quote="Private passage", page=1, lines=[2, 2])
        previous = deepcopy(self.data)
        old = previous["claims"][0]["evidence"][0]
        old["lines"] = [9, 9]
        history = investigate(previous, historical=True)
        self.assertNotIn(1, history["claims"][0]["direct"])
        self.assertGreater(history["ledger_review_count"], 0)
        with TemporaryDirectory() as directory:
            root = Path(directory)
            transcript = root / "current.txt"
            transcript.write_text("Title\nPrivate passage", encoding="utf-8")
            current = root / "current.json"
            current.write_text(json.dumps(self.data), encoding="utf-8")
            before = root / "before.json"
            before.write_text(json.dumps(previous), encoding="utf-8")
            output = subprocess.check_output([sys.executable, "-S", SKILL / "scripts/dybdesok.py", current,
                                              "--previous", before, "--source", "A", transcript])
            result = json.loads(output)
            self.assertEqual(result["changes"]["recheck_claims"], ["C"])
            self.assertIn(1, result["claims"][0]["direct"])
            self.assertNotIn(b"Private passage", output)
            for invalid in ([2, 1], [True, 2], [0, 1], [1], None):
                old["lines"] = invalid
                with self.assertRaisesRegex(ValueError, "lines"):
                    investigate(self.data, bindings=[("A", transcript)], previous=previous)

    def test_new_report_is_not_a_new_study_and_an_empty_search_is_not_a_block(self):
        self.data["searches"].extend([
            search("s3", [], number=2),
            {"id": "s4", "round": 3, "purpose": "challenge", "status": "blocked", "reason": "no access",
             "query": "private", "platform": "index", "targets": ["C"], "date": "2026-12-20"},
        ])
        result = investigate(self.data)
        first, second, third = result["rounds"]
        self.assertEqual(first["new_origins"], ["study"])
        self.assertEqual(second["new_origins"], [])
        self.assertEqual(second["new_sources"], ["B"])
        self.assertEqual(second["repeated_sources"], ["A"])
        self.assertEqual(second["empty"], ["s3"])
        self.assertEqual(third["blocked"], ["s4"])
        self.assertEqual(third["run"], [])
        record = result["claims"][0]
        self.assertEqual(record["shared_origins"], {"study": ["A", "B"]})
        self.assertEqual(record["challenges_run"], ["s2"])
        self.assertEqual(record["direct"], [1])
        self.assertEqual(record["actions"], [])
        self.assertNotIn("private", json.dumps(result).lower())
        self.assertNotIn("example.org", json.dumps(result))

    def test_plans_and_challenges_for_other_claims_do_not_discharge_a_gap(self):
        self.data["claims"].append({"id": "D", "text": "Other claim"})
        self.data["searches"].append({"id": "s3", "purpose": "challenge", "status": "planned",
                                      "query": "Other", "platform": "Index", "targets": ["D"]})
        result = investigate(self.data)
        item = result["claims"][1]
        self.assertEqual(item["state"], "unresolved")
        self.assertEqual(item["actions"], ["discover", "challenge"])
        self.assertEqual(item["planned"], ["s3"])
        self.assertEqual(len(result["rounds"]), 2)

    def test_checking_an_alternative_requires_reading_its_results_for_each_claim(self):
        self.comparison()
        previous = deepcopy(self.data)
        self.data["searches"].append(search("s4", ["D", "A"], purpose="challenge", number=4,
                                            targets=("C", "R")))
        result = investigate(self.data, previous=previous)
        self.assertEqual([row["unassessed"] for row in result["claims"]], [["D"], ["A"]])
        self.assertEqual(result["next"][0], {"action": "review_challenge", "targets": ["C", "R"]})
        self.assertEqual(result["changes"]["recheck_comparisons"], ["scores"])
        self.data["claims"][0]["set_aside"] = [{"source": "D", "reason": "Private, different population"}]
        self.data["claims"][1]["evidence"].append(evidence("A", "contradicts"))
        revised = investigate(self.data)
        self.assertFalse(any(row["unassessed"] for row in revised["claims"]))
        self.assertEqual(revised["claims"][0]["set_aside"], ["D"])
        self.assertEqual(revised["claims"][1]["state"], "conflict")
        self.assertNotIn("Private", json.dumps(revised))

    def test_empty_or_irrelevant_challenge_results_leave_the_question_open(self):
        self.data["searches"][1]["found"] = []
        self.data["claims"][0]["evidence"] = [evidence("A")]
        self.data["claims"][0]["public_terms"] = ["student feedback"]
        first = investigate(self.data, queries="en")
        self.assertEqual(first["claims"][0]["empty_challenges"], ["s2"])
        self.assertEqual(first["claims"][0]["actions"], ["challenge"])
        self.assertEqual({row["purpose"] for row in first["drafts"]}, {"challenge"})
        self.data["searches"][1]["found"] = ["B"]
        self.data["claims"][0]["set_aside"] = [{"source": "B", "reason": "Different question"}]
        self.assertEqual(investigate(self.data)["claims"][0]["actions"], ["challenge"])

    def test_cannot_silently_discard_cited_unknown_or_duplicate_hits(self):
        self.data["claims"][0]["evidence"] = [evidence("A")]
        skip = {"source": "B", "reason": "Different sample"}
        for choices in ([skip, skip], [dict(skip, source="A")], [dict(skip, source="missing")],
                        [dict(skip, reason=" ")]):
            self.data["claims"][0]["set_aside"] = choices
            with self.subTest(choices=choices), self.assertRaises(ValueError):
                investigate(self.data)

    def test_cannot_claim_direct_evidence_from_metadata_untraced_sources_or_leads(self):
        self.data["sources"][0]["access"] = "abstract"
        self.data["sources"][1]["role"] = "lead"
        self.data["sources"].append(source("X"))
        self.data["claims"][0]["evidence"].append(evidence("X", "contradicts"))
        item = investigate(self.data)["claims"][0]
        self.assertEqual(item["unresolved"], [1, 2, 3])
        self.assertEqual(item["checks"], {"check_access": [1], "follow_lead": [2], "missing_route": [3]})
        self.assertEqual(item["state"], "unresolved")
        self.assertFalse(item["direct"])

    def test_both_sides_of_an_internal_conflict_stay_visible(self):
        self.data["claims"][0]["evidence"].append(evidence("A", "contradicts"))
        item = investigate(self.data)["claims"][0]
        self.assertEqual(item["state"], "conflict")
        self.assertEqual(item["evidence"]["contradicts"], [3])
        self.assertEqual(item["actions"][0], "reconcile")

    def test_unknown_or_incomplete_origins_require_review(self):
        self.data["sources"][0]["origins"] = []
        self.data["sources"][1]["partial_origins"] = True
        result = investigate(self.data)
        self.assertEqual([r["unmapped"] for r in result["rounds"]], [["A"], ["B"]])
        self.assertEqual(result["claims"][0]["checks"]["check_origins"], [1, 2])

    def test_invalid_round_dates_targets_and_discovery_references_are_rejected(self):
        for change in [{"date": "2026-12-19"}, {"round": 0}, {"round": True}, {"targets": ["ghost"]},
                       {"targets": ["C", "C"]}, {"found": ["Z"]}, {"round": "2"}]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                row = deepcopy(self.data)
                row["searches"][1].update(change)
                investigate(row)
        self.data["searches"][0]["round"] = 3
        with self.assertRaises(ValueError):
            investigate(self.data)

    def test_passage_checks_downgrade_mismatches_and_preserve_privacy(self):
        self.data["claims"][0]["evidence"][0]["quote"] = "private wording"
        with TemporaryDirectory() as folder:
            file = Path(folder) / "source.txt"
            file.write_text("Completely different.", encoding="utf-8")
            result = investigate(self.data, bindings=[("A", file)])
            self.assertEqual(result["claims"][0]["checks"]["check_passage"], [1, 2])
            self.assertEqual(result["scope"], "source_files")
            self.assertNotIn("private", json.dumps(result).lower())
            file.write_text("private wording", encoding="utf-8")
            item = investigate(self.data, bindings=[("A", file)])["claims"][0]
            self.assertEqual(item["direct"], [1])

    def test_screening_requires_matching_titles_as_well_as_included_ids(self):
        selected = json.loads((SKILL / "assets/litteraturutvalg.json").read_text(encoding="utf-8"))
        row = selected["records"][0]
        self.data["sources"][0]["id"] = row["id"]
        self.data["claims"][0]["evidence"][0]["source"] = row["id"]
        self.data["searches"][0]["found"] = [row["id"]]
        self.data["searches"][1]["found"] = ["B"]
        result = investigate(self.data, selection=selected)
        self.assertEqual(result["claims"][0]["checks"], {"check_identity": [1], "outside_selection": [2]})
        self.assertFalse(result["claims"][0]["direct"])
        self.data["sources"][0]["title"] = row["title"].upper().replace(" ", "  ")
        self.assertEqual(investigate(self.data, selection=selected)["claims"][0]["direct"], [1])

    def test_caption_passages_need_a_bound_manual_track_and_a_time_window(self):
        folder = SKILL / "assets/research"
        video = json.loads((folder / "video-ledger.json").read_text(encoding="utf-8"))
        video["sources"][0].update(role="primary", supplied=True, origins=["seminar"])
        video["searches"] = []
        files = [("V1", folder / "seminar.vtt")]
        self.assertEqual(investigate(video, bindings=files)["claims"][0]["direct"], [1])
        self.assertEqual(investigate(video)["claims"][0]["checks"], {"check_passage": [1]})
        for field, value in [("track", "automatic"), ("track", "translation"), ("track_language", None),
                             ("track", None), ("interval", None)]:
            edited = deepcopy(video)
            if field == "interval":
                for key in ("start", "end"):
                    del edited["claims"][0]["evidence"][0][key]
            elif value is None:
                del edited["sources"][0][field]
            else:
                edited["sources"][0][field] = value
            with self.subTest(field=field, value=value):
                claim = investigate(edited, bindings=files)["claims"][0]
                self.assertFalse(claim["direct"])
                self.assertEqual(claim["checks"]["check_passage"], [1])

    def test_overlapping_captions_require_review_even_for_an_exact_quote(self):
        self.data["sources"][0].update(track="manual", track_language="en")
        self.data["claims"][0]["evidence"][0].update(quote="Test", start="00:00:00.000", end="00:00:02.000")
        with TemporaryDirectory() as folder:
            file = Path(folder) / "a.vtt"
            file.write_text("WEBVTT\n\n00:00.000 --> 00:02.000\nTest\n\n00:01.000 --> 00:03.000\nOther\n",
                            encoding="utf-8")
            claim = investigate(self.data, bindings=[("A", file)])["claims"][0]
            self.assertEqual(claim["checks"]["check_passage"], [1, 2])
            self.assertEqual(claim["direct"], [])

    def contrast(self):
        self.data["sources"][1]["role"] = "synthesis"
        claim = self.data["claims"][0]
        for item, unit in zip(claim["evidence"], ["score", "standardized"]):
            item["basis"] = {"population": "sample", "contrast": "two groups", "outcome": "score",
                             "follow_up": "day 1", "unit": unit}
        row = {"id": "test1", "means_at": 1, "estimate_at": 2, "origin": "study",
               "metric": "standardized_mean_difference", "positive_for": "Private A",
               "means": {"Private A": 0.23, "Private B": 0.30}, "estimate": 0.35}
        claim["directions"] = [row]
        return row

    def test_sign_check_respects_orientation_and_leaves_group_data_private(self):
        row = self.contrast()
        for group, estimate, expected in [("Private A", 0.35, "opposite"), ("Private B", 0.35, "same"),
                                          ("Private A", -0.35, "same"), ("Private B", -0.35, "opposite"),
                                          ("Private A", 0, "check_zero")]:
            with self.subTest(group=group, estimate=estimate):
                row.update(positive_for=group, estimate=estimate)
                result = investigate(self.data)
                item = result["claims"][0]
                self.assertEqual(item["directions"][0]["status"], expected)
                self.assertEqual("check_direction" in item["actions"], expected != "same")
                self.assertNotIn("Private", json.dumps(result))
                self.assertNotIn("0.23", json.dumps(result))
        row["means"]["Private B"] = 0.23
        row["estimate"] = 0.01
        self.assertEqual(investigate(self.data)["claims"][0]["directions"][0]["status"], "check_zero")

    def test_sign_check_requires_access_a_shared_study_and_matching_basis(self):
        self.contrast()
        for path, value, expected in [
            (("sources", 1, "origins"), ["another"], "review_basis"),
            (("sources", 1, "access"), "abstract", "unresolved"),
            (("claims", 0, "evidence", 0, "basis", "follow_up"), "day 2", "review_basis"),
            (("claims", 0, "evidence", 0, "basis"), {"unit": "score"}, "review_basis"),
            (("claims", 0, "directions", 0, "metric"), "mean_difference", "review_basis"),
        ]:
            trial = deepcopy(self.data)
            target = trial
            for name in path[:-1]:
                target = target[name]
            target[path[-1]] = value
            with self.subTest(path=path):
                self.assertEqual(investigate(trial)["claims"][0]["directions"][0]["status"], expected)

    def test_raw_mean_differences_require_matching_units_and_keep_zeroes_for_review(self):
        row = self.contrast()
        row.update(metric="mean_difference", estimate=-0.07)
        basis = self.data["claims"][0]["evidence"][1]["basis"]
        basis["unit"] = "score"
        self.assertEqual(investigate(self.data)["claims"][0]["directions"][0]["status"], "same")
        row.update(metric="standardized_mean_difference")
        del basis["unit"]
        self.assertEqual(investigate(self.data)["claims"][0]["directions"][0]["status"], "review_basis")

    def test_sign_check_rejects_uninterpretable_numbers_groups_and_positions(self):
        self.contrast()
        for change in ({"metric": "odds_ratio"}, {"positive_for": "ghost"}, {"means_at": False},
                       {"estimate_at": 3}, {"estimate": float("inf")}, {"estimate": True},
                       {"means": {"Private A": 2, "private a ": 4}}, {"means": {"Private A": 2}},
                       {"means": {"Private A": "0.9", "Private B": 0.2}}):
            trial = deepcopy(self.data)
            trial["claims"][0]["directions"][0].update(change)
            with self.subTest(change=change), self.assertRaises(ValueError):
                investigate(trial)

    def comparison(self):
        self.data["sources"].append(source("D", origin="other"))
        right = {"id": "R", "text": "Other claim", "evidence": [evidence("D")]}
        self.data["claims"].append(right)
        for claim in self.data["claims"]:
            claim["evidence"][0]["basis"] = {"unit": "private unit", "outcome": "test"}
        self.data["searches"].append(search("s3", ["D"], number=3, targets=("R",)))
        self.data["comparisons"] = [{"id": "scores", "left": "C", "right": "R",
                                    "dimensions": ["unit", "outcome"]}]
        return right["evidence"][0]

    def test_comparison_detects_gaps_and_different_dimensions_without_exposing_labels(self):
        e = self.comparison()
        self.assertEqual(investigate(self.data)["comparisons"][0]["status"], "labels_match")
        e["basis"] = {"unit": "private percentage"}
        result = investigate(self.data)["comparisons"][0]
        self.assertEqual(result["status"], "review_basis")
        self.assertEqual(result["different_basis"], ["unit"])
        self.assertEqual(result["missing_basis"], {"R": ["outcome"]})
        self.assertNotIn("private", json.dumps(result))

    def test_an_exact_passage_does_not_clear_an_altered_statement_or_its_comparison(self):
        evidence = self.comparison()
        evidence["quote"] = "Private report recorded 9 respondents."
        claim = self.data["claims"][-1]
        claim["text"] = "The study reported “14 respondents”."
        with TemporaryDirectory() as tmp:
            source = Path(tmp) / "page.txt"
            source.write_text(evidence["quote"], encoding="utf-8")
            result = investigate(self.data, bindings=[("D", source)], queries="en")
            side = result["claims"][-1]
            self.assertEqual(side["direct"], [1])
            self.assertEqual(side["claim_checks"], {"quantities": [1], "quotations": [1]})
            self.assertIn({"action": "check_claim", "targets": ["R"]}, result["next"])
            self.assertEqual(result["comparisons"][0]["check_claims"], ["R"])
            self.assertNotIn("private", json.dumps(result).lower())
            self.assertNotIn("respondents", json.dumps(result))
            claim["text"] = "The study reported “9 respondents”."
            revised = investigate(self.data, bindings=[("D", source)])
            self.assertNotIn("check_claim", revised["claims"][-1]["actions"])
            self.assertFalse(revised["comparisons"][0]["check_claims"])

    def test_negation_and_time_order_need_a_reader_even_with_identical_numbers(self):
        claim = self.data["claims"][0]
        claim["text"] = "From 9 to 14 the number increased."
        claim["evidence"][0]["quote"] = "From 14 to 9 the number did not increase."
        result = investigate(self.data, queries="en")
        self.assertEqual(result["next"][0], {"action": "check_claim", "targets": ["C"]})
        self.assertEqual(result["claims"][0]["claim_checks"], {"wording": ["negation"], "order": True})
        self.assertEqual(result["drafts"], [])

    def test_abstract_or_context_only_cannot_complete_a_comparison(self):
        e = self.comparison()
        self.data["sources"][-1]["access"] = "abstract"
        self.assertEqual(investigate(self.data)["comparisons"][0]["missing_side"], ["R"])
        self.data["sources"][-1]["access"] = "excerpt"
        e["assessment"] = "limits"
        self.assertEqual(investigate(self.data)["comparisons"][0]["status"], "one_sided")

    def test_shared_material_and_conflicts_remain_visible_when_labels_match(self):
        e = self.comparison()
        e["source"] = "A"
        self.data["claims"][-1]["evidence"].append({**e, "assessment": "contradicts"})
        item = investigate(self.data)["comparisons"][0]
        self.assertEqual(item["shared_sources"], ["A"])
        self.assertEqual(item["shared_origins"], ["study"])
        self.assertEqual(item["conflicts"], ["R"])
        self.assertNotIn("winner", item)

    def test_comparison_requires_real_alternatives_and_known_dimensions(self):
        self.comparison()
        for change in [{"left": "R"}, {"right": "missing"}, {"dimensions": ["unsupported"]},
                       {"dimensions": []}, {"dimensions": ["unit", "unit"]}]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                copy = deepcopy(self.data)
                copy["comparisons"][0].update(change)
                investigate(copy)
        self.data["comparisons"] *= 2
        with self.assertRaises(ValueError):
            investigate(self.data)

    def test_follow_up_uses_public_terms_only_and_preserves_explicit_opt_in(self):
        self.data["claims"][0]["public_terms"] = ["oversatt eksempel", "åpen skole"]
        self.data["searches"][1]["purpose"] = "trace"
        self.data["searches"][0]["id"] = "Next1"
        self.data["searches"][0]["query"] = "OVERSATT  eksempel åpen skole replikasjon"
        result = investigate(self.data)
        self.assertNotIn("drafts", result)
        self.assertNotIn("skole", json.dumps(result))
        self.assertEqual(result["next"], [{"action": "challenge", "targets": ["C"]}])
        snapshot = deepcopy(self.data)
        proposed = investigate(self.data, queries="nb")["drafts"]
        self.assertEqual(self.data, snapshot)
        self.assertEqual(len(proposed), 1)
        self.assertEqual(proposed[0]["id"], "Next2")
        self.assertEqual(proposed[0]["query"], "oversatt eksempel åpen skole ingen effekt")
        self.assertEqual(proposed[0]["round"], 3)
        self.assertEqual(proposed[0]["status"], "planned")
        self.data["searches"].extend(proposed)
        rerun = investigate(self.data, queries="nb")
        self.assertEqual(rerun["drafts"], [])
        self.assertEqual(rerun["claims"][0]["challenges_run"], [])

    def test_changed_evidence_changes_the_recommended_search(self):
        claim = self.data["claims"][0]
        claim["public_terms"] = ["lecture notes"]
        self.assertEqual(investigate(self.data, queries="en")["drafts"], [])
        claim["evidence"].append(evidence("A", "contradicts"))
        item = investigate(self.data, queries="en")
        self.assertEqual(item["next"][0]["action"], "reconcile")
        self.assertEqual(item["drafts"][0]["purpose"], "status")
        self.assertTrue(all(row["targets"] == ["C"] for row in item["drafts"]))
        self.assertNotIn("private", json.dumps(item).lower())

    def test_drafts_do_not_fall_back_to_private_text_and_merge_identical_targets(self):
        self.data["claims"] = [{"id": k, "text": "Sensitive " + k} for k in ("C", "D")]
        self.data["searches"] = []
        self.assertEqual(investigate(self.data, queries="en")["drafts"], [])
        for claim in self.data["claims"]:
            claim["public_terms"] = ["lecture notes"]
        plans = investigate(self.data, queries="en")["drafts"]
        self.assertEqual([row["targets"] for row in plans], [["C", "D"]] * 3)
        self.assertNotIn("Sensitive", json.dumps(plans))

    def test_full_text_draft_targets_the_specific_unread_source(self):
        self.data["claims"][0]["public_terms"] = ["study A"]
        self.data["sources"][1]["access"] = "abstract"
        self.assertEqual(investigate(self.data, queries="en")["drafts"], [])
        self.data["sources"][1]["public_terms"] = ["study B"]
        draft, = investigate(self.data, queries="en")["drafts"]
        self.assertIn("study B", draft["query"])
        self.assertNotIn("study A", draft["query"])

    def test_reject_links_account_details_and_malformed_search_terms(self):
        self.data["searches"][1]["purpose"] = "trace"
        for invalid in ["https://example.org", "id=9", "a@b.net", "\n", 42]:
            self.data["claims"][0]["public_terms"] = [invalid]
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                investigate(self.data, queries="en")

    def test_comparability_checks_target_each_side(self):
        self.comparison()["basis"]["unit"] = "proportion"
        result = investigate(self.data)
        self.assertIn({"action": "align_basis", "targets": ["C", "R"]}, result["next"])

    def test_resume_distinguishes_a_completed_plan_from_an_added_attempt(self):
        self.data["searches"].append({"id": "s3", "purpose": "challenge", "status": "planned",
                                     "query": "private query s3", "platform": "Web", "targets": ["C"]})
        saved = deepcopy(self.data)
        self.data["sources"].append(source("D", origin="second"))
        self.data["claims"][0]["evidence"].append(evidence("D", "contradicts"))
        self.data["searches"][-1] = search("s3", ["D"], purpose="challenge", number=3)
        self.data["searches"].append({"id": "s4", "round": 3, "purpose": "challenge", "status": "blocked",
                                      "reason": "no access", "query": "private", "platform": "Index",
                                      "targets": ["C"], "date": "2026-12-20"})
        result = investigate(self.data, previous=saved)
        delta = result["changes"]
        self.assertEqual(delta["new_runs"], ["s3"])
        self.assertEqual(delta["new_blocks"], ["s4"])
        self.assertEqual(delta["added"], {"sources": ["D"], "searches": ["s4"], "claims": [], "comparisons": []})
        self.assertEqual(delta["recheck_claims"], ["C"])
        self.assertEqual(result["claims"][0]["state"], "conflict")
        self.assertEqual(saved["searches"][-1]["status"], "planned")
        self.assertNotIn("private", json.dumps(delta).lower())

    def test_resume_marks_dependents_when_access_changes(self):
        saved = deepcopy(self.data)
        saved["sources"][0]["access"] = "metadata"
        delta = investigate(self.data, previous=saved)["changes"]
        self.assertEqual(delta["revised_sources"], ["A"])
        self.assertEqual(delta["recheck_claims"], ["C"])
        self.assertFalse(delta["new_runs"])

    def test_resume_rejects_rewritten_history_and_repurposed_ids(self):
        saved = deepcopy(self.data)
        for group, change in [("claims", {"text": "New claim"}), ("sources", {"locator": "elsewhere"}),
                              ("searches", {"scope": "Changed historical scope"})]:
            copied = deepcopy(self.data)
            copied[group][0].update(change)
            with self.subTest(group=group), self.assertRaises(ValueError):
                investigate(copied, previous=saved)
        self.data["question"] = "Another project"
        with self.assertRaisesRegex(ValueError, "question"):
            investigate(self.data, previous=saved)

    def test_resume_follows_a_new_route_to_an_existing_claim_and_its_comparison(self):
        self.comparison()
        self.data["searches"].pop()
        saved = deepcopy(self.data)
        self.assertEqual(investigate(saved)["comparisons"][0]["status"], "one_sided")
        self.data["searches"].append(search("s4", ["D"], number=4, targets=("R",)))
        result = investigate(self.data, previous=saved)
        delta = result["changes"]
        self.assertEqual(delta["newly_traced"], ["D"])
        self.assertEqual(delta["revised_sources"], [])
        self.assertEqual(delta["recheck_claims"], ["R"])
        self.assertEqual(delta["recheck_comparisons"], ["scores"])
        self.assertEqual(result["comparisons"][0]["status"], "labels_match")

    def test_resume_keeps_previous_comparisons_and_accepts_new_questions_as_new_pairs(self):
        before = deepcopy(self.data)
        self.comparison()
        self.assertEqual(investigate(self.data, previous=before)["changes"]["added"]["comparisons"], ["scores"])
        for change in ({"dimensions": ["population"]}, {"left": "R", "right": "C"}, None):
            after = deepcopy(self.data)
            if change:
                after["comparisons"][0].update(change)
            else:
                del after["comparisons"]
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "comparison"):
                investigate(after, previous=self.data)

    def test_resume_rejects_lost_and_reassigned_plans(self):
        saved = deepcopy(self.data)
        saved["searches"].append({"id": "s3", "purpose": "discover", "status": "planned",
                                  "query": "saved plan", "platform": "Web", "targets": ["C"]})
        with self.assertRaisesRegex(ValueError, "previous searches"):
            investigate(self.data, previous=saved)
        self.data["searches"].append(search("s3", [], number=3))
        with self.assertRaisesRegex(ValueError, "new ID"):
            investigate(self.data, previous=saved)

    def test_worked_case_distinguishes_sources_from_studies_and_searches_from_plans(self):
        log = json.loads((SKILL / "assets/research/notes-ledger.json").read_text(encoding="utf-8"))
        result = investigate(log)
        self.assertEqual(len(result["rounds"]), 8)
        self.assertEqual(len(result["searches"]["run"]), 25)
        self.assertEqual(result["searches"]["blocked"], ["Q11"])
        self.assertEqual(result["searches"]["planned"], ["Index3"])
        self.assertIn("Index1", result["searches"]["run"])
        self.assertEqual(result["rounds"][5]["new_sources"], ["B"])
        self.assertEqual(result["rounds"][5]["new_origins"], [])
        self.assertEqual(result["rounds"][6]["new_sources"], ["Cr"])
        self.assertEqual(result["rounds"][6]["new_origins"], [])
        self.assertEqual(result["rounds"][7]["empty"], ["Q18"])
        by_id = {row["claim"]: row for row in result["claims"]}
        self.assertFalse(any(c["unassessed"] for c in result["claims"]))
        self.assertEqual(by_id["Counts"]["state"], "conflict")
        self.assertEqual(by_id["Direction"]["directions"][0]["status"], "opposite")
        self.assertEqual(by_id["Direction"]["state"], "conflict")
        self.assertEqual(by_id["Direction"]["empty_challenges"], ["Q18"])
        self.assertEqual(result["next"][0], {"action": "check_direction", "targets": ["Direction"]})
        self.assertEqual(by_id["Replication"]["state"], "counterevidence")
        self.assertEqual(by_id["Pooled"]["checks"]["check_access"], [2])
        self.assertEqual(result["comparisons"][0]["different_basis"], ["unit"])
        reviews = result["comparisons"][-1]
        self.assertEqual(reviews["shared_origins"],
                         ["Kirkland", "Morehead1", "Morehead2", "Princeton1", "Princeton2", "Tufts"])
        self.assertIn("follow_up", reviews["different_basis"])
        self.assertNotIn("Urry", json.dumps(result))
        self.assertNotIn("https://", json.dumps(result))

    def test_web_ledger_works_unchanged_with_python_without_site_packages(self):
        call = subprocess.run([sys.executable, "-S", "scripts/dybdesok.py", "assets/research/web-ledger.json"],
                              cwd=SKILL, capture_output=True, text=True, check=True)
        result = json.loads(call.stdout)
        self.assertEqual(result["searches"]["planned"], ["db1"])
        self.assertEqual(len(result["rounds"]), 1)
        self.assertEqual(result["claims"][1]["state"], "counterevidence")
        self.assertNotIn("lecture", call.stdout.lower())
