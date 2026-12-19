"""Exercise the research ledger with traceable and unresolved claims."""

import json
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

SKILL = Path(__file__).resolve().parents[1] / "skills/academic-skill"
with patch.object(sys, "path", [str(SKILL / "scripts"), *sys.path]):
    import sjekk_forskningslogg as ledger


class ResearchLedger(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((SKILL / "assets/forskningslogg.json").read_text(encoding="utf-8"))

    def test_json_reader_preserves_bom_input_and_rejects_ambiguous_evidence(self):
        with TemporaryDirectory() as directory:
            source = Path(directory) / "log.json"
            source.write_text(json.dumps(self.data), encoding="utf-8-sig")
            self.assertEqual(ledger.read_json(source), self.data)
            for raw, message in (
                ('{"claims":[{"assessment":"limits","assessment":"supports"}]}', "Duplicate JSON field"),
                ('{"sample": NaN}', "Invalid JSON number"),
            ):
                with self.subTest(raw=raw), self.assertRaisesRegex(ValueError, message):
                    source.write_text(raw, encoding="utf-8")
                    ledger.read_json(source)

    def test_selection_uses_report_ids_not_study_ids(self):
        data = ledger.read_json(SKILL / "assets/ordlistebelegg.json")
        selection = ledger.read_json(SKILL / "assets/litteraturutvalg.json")
        self.assertEqual(ledger.audit(data, selection), (2, 2, []))
        data["sources"][0]["id"] = "B2"
        data["claims"][0]["evidence"][0]["source"] = "B2"
        _, _, items = ledger.audit(data, selection)
        self.assertIn("B2: source outside included reports", items)
        self.assertIn("A1: included report missing from ledger", items)
        self.assertIn("bruk1: no recorded support from a full text or excerpt", items)

    def test_title_conflict_is_visible_even_when_report_ids_match(self):
        data = ledger.read_json(SKILL / "assets/ordlistebelegg.json")
        selection = ledger.read_json(SKILL / "assets/litteraturutvalg.json")
        data["sources"][0]["title"] = "ORDLISTE   i første semester"
        self.assertEqual(ledger.audit(data, selection)[2], [])
        data["sources"][0]["title"] = "Unrelated report from another review"
        self.assertIn("A1: report title differs between logs", ledger.audit(data, selection)[2])

    def test_cli_rejects_null_instead_of_skipping_requested_selection(self):
        with TemporaryDirectory() as directory:
            selection = Path(directory) / "selection.json"
            selection.write_text("null", encoding="utf-8")
            result = subprocess.run(
                [sys.executable, "-B", str(SKILL / "scripts/sjekk_forskningslogg.py"),
                 str(SKILL / "assets/forskningslogg.json"), "--selection", str(selection)],
                capture_output=True, encoding="utf-8",
            )
            self.assertEqual(result.returncode, 2)
            self.assertIn("Selection: expected a JSON object", result.stderr)
            self.assertEqual(result.stdout, "")

    def test_incomplete_selection_and_unused_sources_need_review(self):
        data = ledger.read_json(SKILL / "assets/ordlistebelegg.json")
        selection = ledger.read_json(SKILL / "assets/litteraturutvalg.json")
        data["claims"].pop()
        selection["searches"][1]["hits"] += 1
        self.assertEqual(ledger.audit(data)[2], [])
        _, _, items = ledger.audit(data, selection)
        self.assertIn("B3: included report has no evidence entry", items)
        self.assertIn("B: 1 hits missing from export", items)

    def test_example_has_recorded_support(self):
        self.assertEqual(ledger.audit(self.data), (1, 1, []))

    def test_unquoted_ledger_scope_is_explicit_even_when_links_are_valid(self):
        script = SKILL / "scripts/sjekk_forskningslogg.py"
        args = [sys.executable, "-S", str(script), str(SKILL / "assets/forskningslogg.json")]
        human = subprocess.check_output(args, encoding="utf-8")
        self.assertIn("Scope: ledger structure", human)
        result = json.loads(subprocess.check_output(args + ["--json"]))
        self.assertEqual(result["scope"], "structure")
        self.assertEqual(result["review"], [])
        self.assertNotIn(self.data["claims"][0]["text"], json.dumps(result))

    def test_abstract_alone_leaves_claim_open(self):
        self.data["sources"][0]["access"] = "abstract"
        _, _, items = ledger.audit(self.data)
        self.assertTrue(any("abstract" in item for item in items))
        self.assertTrue(any("no recorded support" in item for item in items))

    def test_counterevidence_is_flagged_even_with_support(self):
        self.data["claims"][0]["evidence"].append(
            {"source": "mandag", "location": "Table 2", "assessment": "contradicts"}
        )
        _, _, items = ledger.audit(self.data)
        self.assertEqual(items, ["c1: mandag (contradicts, excerpt)"])

    def test_unknown_source_and_missing_text_location_are_errors(self):
        evidence = self.data["claims"][0]["evidence"][0]
        evidence["source"] = "unknown"
        with self.assertRaisesRegex(ValueError, "unknown source"):
            ledger.audit(self.data)
        evidence["source"] = "mandag"
        del evidence["location"]
        with self.assertRaisesRegex(ValueError, "location"):
            ledger.audit(self.data)

    def test_compare_claim_against_recorded_quote_without_pretending_to_read_a_file(self):
        data = ledger.read_json(SKILL / "assets/ordlistebelegg.json")
        claim = data["claims"][0]
        self.assertEqual(ledger.report(data)["scope"], "recorded_quotes")
        self.assertEqual(ledger.audit(data)[2], [])
        claim["text"] = claim["text"].replace("9 av 14", "14 av 14")
        result = ledger.report(data)
        self.assertIn("bruk1: quantity 1 not found in supporting quotes", result["review"])
        self.assertEqual(result["quantities"][0], {"claim": "bruk1", "checked": 1, "unmatched": [1]})
        self.assertNotIn(claim["evidence"][0]["quote"], str(result))

    def test_example_satisfies_both_the_selection_and_the_passage_checks(self):
        assets = SKILL / "assets"
        data = ledger.read_json(assets / "ordlistebelegg.json")
        selection = ledger.read_json(assets / "litteraturutvalg.json")
        bindings = [(key, assets / f"ordliste-{key}.txt") for key in ("A1", "B3")]
        result = ledger.report(data, selection, bindings=bindings)
        self.assertEqual(result["review"], [])
        self.assertEqual([match["line"] for match in result["matches"]], [5, 5, 8])
        first = data["claims"][0]
        first["text"] = first["text"].replace("9 av 14", "14 av 14")
        self.assertIn("quantity 1", ledger.report(data, selection, bindings=bindings)["review"][0])
        link = first["evidence"][0]
        link["quote"] = link["quote"].replace("9 av 14", "14 av 14")
        self.assertIn("not_found", ledger.report(data, selection, bindings=bindings)["review"][0])

    def test_unsupported_quote_cannot_resolve_a_mismatch(self):
        claim = self.data["claims"][0]
        claim["text"] = "All 14 of 14 agreed."
        item = claim["evidence"][0]
        item["quote"] = "9 of 14 agreed."
        for assessment in ("contradicts", "limits", "pending"):
            claim["evidence"] = [item, dict(item, assessment=assessment, quote=claim["text"])]
            self.assertEqual(ledger.report(self.data)["quantities"][0]["unmatched"], [1])

    def test_blank_or_malformed_quotes_are_invalid(self):
        for value in ("", None, [], 5):
            self.data["claims"][0]["evidence"][0]["quote"] = value
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "quote"):
                ledger.audit(self.data)


class LedgerSources(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.path = self.root / "source.txt"
        self.path.write_text("Preface\f9 av 14 svarte.", encoding="utf-8")
        self.data = ledger.read_json(SKILL / "assets/forskningslogg.json")
        self.claim = self.data["claims"][0]
        self.claim["text"] = "9 of 14 responded."
        self.link = self.claim["evidence"][0]
        self.link.update(quote="9 av 14 svarte.", page=2)
        self.bindings = [("mandag", self.path)]

    def test_linked_quote_must_appear_in_the_bound_document(self):
        result = ledger.report(self.data, bindings=self.bindings)
        self.assertEqual(result["scope"], "source_files")
        self.assertFalse(result["review"])
        self.assertEqual(result["matches"][0]["pages"], [2])
        self.link["quote"] = self.claim["text"] = "14 av 14 svarte."
        mismatch = ledger.report(self.data, bindings=self.bindings)
        self.assertIn("not_found", mismatch["review"][0])
        self.assertEqual(mismatch["quantities"], [])

    def test_wrong_page_and_absent_file_are_reported_individually(self):
        self.link["page"] = 1
        self.data["sources"].append(dict(self.data["sources"][0], id="B"))
        self.claim["evidence"].append(dict(self.link, source="B"))
        result = ledger.report(self.data, bindings=self.bindings)
        self.assertEqual([m["status"] for m in result["matches"]], ["wrong_page", "no_file"])
        self.assertEqual(result["matches"][0]["other_pages"], [2])
        self.assertEqual(len(result["review"]), 2)

    def test_no_silent_pass_for_ledger_without_passages_in_source_mode(self):
        del self.link["quote"]
        with self.assertRaisesRegex(ValueError, "page"):
            ledger.report(self.data)
        del self.link["page"]
        self.assertIn("no_quote", ledger.report(self.data, bindings=self.bindings)["review"][0])

    def test_cli_shows_blank_pages_once_without_rejecting_readable_evidence(self):
        self.path.write_text("\f9 av 14 svarte.", encoding="utf-8")
        self.claim["evidence"].append(self.link.copy())
        source = self.root / "ledger.json"
        source.write_text(json.dumps(self.data), encoding="utf-8")
        cmd = [sys.executable, "-S", str(SKILL / "scripts/sjekk_forskningslogg.py"), str(source),
               "--source", "mandag", str(self.path)]
        human = subprocess.check_output(cmd, encoding="utf-8")
        self.assertEqual(human.count("mandag: blank or unreliable text on page(s) [1] of 2"), 1)
        output = json.loads(subprocess.check_output(cmd + ["--json"]))
        self.assertEqual(output["coverage"], {"mandag": {"pages": 2, "unreadable_pages": [1]}})
        self.assertEqual(output["review"], [])

    def test_cli_distinguishes_mismatch_and_bad_input(self):
        source = self.root / "ledger.json"
        cmd = [sys.executable, "-S", str(SKILL / "scripts/sjekk_forskningslogg.py"), str(source),
               "--json", "--source", "mandag", str(self.path)]
        for page, code in ((2, 0), (1, 1), (0, 2), (None, 2), (True, 2)):
            self.link["page"] = page
            source.write_text(json.dumps(self.data), encoding="utf-8")
            result = subprocess.run(cmd, capture_output=True, encoding="utf-8")
            self.assertEqual(result.returncode, code, result.stderr)
            if code == 2:
                self.assertFalse(result.stdout)
            else:
                self.assertEqual(bool(json.loads(result.stdout)["review"]), code == 1)
                self.assertNotIn("svarte", result.stdout)

    def test_direct_quotes_cannot_change_words_while_preserving_the_numbers(self):
        self.claim["text"] = 'De skrev «9 av 14 svarte» og "14 uteble".'
        checked = ledger.report(self.data, bindings=self.bindings)
        self.assertEqual(checked["direct_quotes"], [{"claim": "c1", "checked": 2, "unmatched": [2]}])
        self.assertIn("c1: direct quotation 2 not found in a supporting passage", checked["review"])
        self.claim["text"] = "De skrev “9 av 14 uteble”."
        checked = ledger.report(self.data, bindings=self.bindings)
        self.assertEqual(checked["quantities"][0]["unmatched"], [])
        self.assertEqual(checked["direct_quotes"][0]["unmatched"], [1])

    def test_removing_a_negation_prompts_review_even_with_equal_numbers(self):
        self.link["quote"] = "9 av 14 svarte ikke."
        self.path.write_text("Preface\f9 av 14 svarte ikke.", encoding="utf-8")
        result = ledger.report(self.data, bindings=self.bindings)
        self.assertEqual(result["matches"][0]["status"], "exact")
        self.assertEqual(result["review"], ["c1: compare wording in context (negation)"])

    def test_changed_written_count_in_second_semester_example(self):
        data = ledger.read_json(SKILL / "assets/ordlistebelegg.json")
        claim = data["claims"][1]
        claim["text"] = claim["text"].replace("fem av de åtte", "sju av de åtte")
        self.assertEqual(ledger.report(data)["quantities"][1],
                         {"claim": "bruk2", "checked": 2, "unmatched": [2]})

    def test_mixed_coverage_and_unused_bindings_are_visible(self):
        self.claim["evidence"].append({"source": "mandag", "assessment": "supports", "location": "B"})
        self.assertIn("has no recorded quote", ledger.report(self.data)["review"][0])
        self.data["sources"].append(dict(self.data["sources"][0], id="extra"))
        bindings = [*self.bindings, ("extra", self.path)]
        result = ledger.report(self.data, bindings=bindings)
        self.assertEqual(result["review"], [
            "c1: mandag evidence 2 (no_quote)", "extra: supplied file has no evidence entry",
        ])
