"""Keep evidence extraction at the correct study, report and measurement level."""

import sys
import unittest
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

SKILL = Path(__file__).resolve().parents[1] / "skills/academic-skill"
with patch.object(sys, "path", [str(SKILL / "scripts"), *sys.path]):
    import litteraturmatrise as matrix
    import matrisetekst
    from forskningsdata import read_json
    from utvalgstabell import csv_bytes, read_rows


class Matrix(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "matrix.csv"
        self.log = read_json(SKILL / "assets/litteraturutvalg.json")

    def sample(self):
        content, report = matrix.template(self.log)
        self.path.write_bytes(content)
        return [row for _, row in read_rows(self.path, matrix.COLUMNS)], report

    def test_study_report_pairs_are_the_rows_and_metadata_stays_private(self):
        self.log["records"][0].update(study_ids=["kurs1", "kurs2"], note="Private")
        original = deepcopy(self.log)
        rows, report = self.sample()
        self.assertEqual(report, {"rows": 3, "studies": 2, "reports": 2, "selection_checks": 0})
        self.assertEqual([(r["study_id"], r["report_id"]) for r in rows],
                         [("kurs1", "A1"), ("kurs1", "B3"), ("kurs2", "A1")])
        self.assertEqual(len({row["version"] for row in rows}), 3)
        self.assertNotIn("Private", str(rows))
        self.assertTrue(all(row[field] == "" for field in matrix.FIELDS for row in rows))
        self.assertEqual(self.log, original)

    def test_partial_selections_are_visible_and_empty_selections_create_no_fake_rows(self):
        self.log["searches"][0]["hits"] += 1
        self.assertEqual(self.sample()[1]["selection_checks"], 1)
        self.log["records"].clear()
        with self.assertRaisesRegex(ValueError, "No included"):
            matrix.template(self.log)

    def loaded(self, rows):
        self.path.write_bytes(csv_bytes(matrix.COLUMNS, rows))
        return matrix.observations(self.path, matrix.index(self.log)[1])

    def test_measured_zero_remains_distinct_from_unavailable_or_qualitative_results(self):
        row = self.sample()[0][0]
        rows = [dict(row, status="count", numerator="0", denominator="14"),
                dict(row, status="text", finding="Mixed experiences"),
                *(dict(row, status=status) for status in ("not_measured", "not_reported", "unclear", ""))]
        parsed = self.loaded(rows)
        self.assertEqual(parsed[0].count, (0, 14))
        self.assertTrue(all(r.count is None for r in parsed[1:]))
        self.assertEqual([r.fields["status"] for r in parsed], [r["status"] for r in rows])

    def test_impossible_counts_and_incompatible_fields_are_never_repaired_silently(self):
        row = self.sample()[0][0]
        counts = [dict(status="count", numerator=a, denominator=b) for a, b in (
            ("1", ""), ("0", "0"), ("2", "1"), ("1.5", "2"), ("-1", "2"), ("2", "1,000"))]
        for edits in [*counts, dict(status="unknown"), dict(status="not_reported", numerator="0"),
                      dict(status="not_measured", finding="None"), dict(status="text"), dict(claim_id="A B")]:
            with self.subTest(edits=edits), self.assertRaisesRegex(ValueError, "Row 2"):
                self.loaded([{**row, **edits}])

    def test_rekeyed_excluded_and_stale_rows_are_refused(self):
        row = self.sample()[0][0]
        for edits in ({"title": "Private"}, {"report_id": "B2"}, {"study_id": "S2"}, {"version": "old"}):
            with self.assertRaises(ValueError) as error:
                self.loaded([{**row, **edits}])
            self.assertNotIn("Private", str(error.exception))
        self.log["criteria"] += " Changed"
        with self.assertRaisesRegex(ValueError, "source changed"):
            self.loaded([row])

    def completed(self):
        rows = self.sample()[0]
        for i, row in enumerate(rows):
            row.update(sample="One private course", method="Survey", outcome="Use", timepoint=f"T{i}",
                       group="Course", status="count", numerator="0", denominator="14",
                       location="Table 1", limitation="Self-report")
        return rows

    def analyzed(self, rows, **kwargs):
        self.path.write_bytes(csv_bytes(matrix.COLUMNS, rows))
        return matrix.analyze(self.log, self.path, **kwargs)[1]

    def test_dropped_study_report_links_cannot_hide_behind_other_measurements(self):
        self.log["records"][0]["study_ids"].append("kurs2")
        rows = self.completed()
        result = self.analyzed([*rows[:2], dict(rows[0], timepoint="T3")])
        self.assertEqual((result["studies"], result["reports"], result["rows"]), (2, 2, 3))
        self.assertEqual((result["represented_links"], result["expected_links"]), (2, 3))
        self.assertEqual(result["review"], [{"code": "missing_link", "study_id": "kurs2", "report_id": "A1"}])
        self.assertNotIn("private", str(result))
        self.assertEqual(len(self.analyzed([])["review"]), 3)
        self.assertEqual(self.analyzed(rows)["review"], [])

    def test_report_distinguishes_blank_unclear_and_unreported_evidence(self):
        self.log["searches"][0]["hits"] += 1
        a, b = self.completed()
        a.update(status="not_reported", numerator="", denominator="")
        b.update(status="unclear", numerator="", denominator="", timepoint="")
        report = self.analyzed([a, b, self.sample()[0][0]])
        self.assertEqual(report["unclassified"], 1)
        self.assertEqual(report["statuses"]["not_reported"], 1)
        self.assertEqual(report["statuses"]["count"], 0)
        self.assertEqual([i["code"] for i in report["review"]],
                         ["selection_pending", "missing_context", "unclear_result", "missing_context"])
        self.assertEqual(report["review"][1]["fields"], ["timepoint"])
        self.assertEqual(report["review"][2]["row"], 3)
        self.assertNotIn("Use", str(report))

    def test_possible_overlap_is_visible_between_reports_or_within_one_table(self):
        a, b = self.completed()
        a.update(outcome="På skolen")
        b.update(outcome=" PA\u030A   skolen ", timepoint="t0", numerator="7")
        self.assertEqual(self.analyzed([a, b])["review"], [
            {"code": "possible_overlap", "rows": [2, 3]}, {"code": "conflicting_counts", "rows": [2, 3]}])
        self.assertEqual(self.analyzed([a, a, dict(b, group="Control")])["review"],
                         [{"code": "repeated_measure", "rows": [2, 3]}])
        self.log["records"][-1]["study_ids"] = ["kurs2"]
        updated = self.completed()[1]
        updated.update(outcome=a["outcome"], timepoint=a["timepoint"])
        self.assertEqual(self.analyzed([a, updated])["review"], [])

    def test_changed_denominators_are_context_and_only_within_the_same_outcome_and_group(self):
        a, b = self.completed()
        a.update(numerator="9")
        b.update(numerator="5", denominator="8")
        response = dict(b, outcome="Response", numerator="8", denominator="14")
        summary = self.analyzed([a, response, b])
        self.assertEqual(summary["review"], [])
        self.assertEqual(summary["different_denominators"], [[2, 4]])
        self.assertEqual(self.analyzed([a, dict(b, group="Other")])["different_denominators"], [])
        self.assertEqual(self.analyzed([a, dict(b, timepoint="T0")])["different_denominators"], [])

    def example(self):
        a, b = self.completed()
        a.update(numerator="9", location="Tabell 1", claim_id="bruk1")
        b.update(numerator="5", denominator="8", location="tabell   2", claim_id="bruk2")
        response = dict(b, outcome="Response", location="Metode s. 4", numerator="8", denominator="14")
        return [a, response, b], read_json(SKILL / "assets/ordlistebelegg.json")

    def test_claim_report_and_location_must_all_match_a_single_passage(self):
        rows, ledger = self.example()
        report = self.analyzed(rows, ledger=ledger)
        self.assertEqual(report["scope"], "recorded_quotes")
        self.assertEqual(report["linked_rows"], [2, 3, 4])
        self.assertEqual(report["review"], [])
        self.assertNotIn("semester", str(report))
        rows[0]["claim_id"] = ""
        rows[2]["claim_id"] = "bruk1"
        entries = ledger["claims"][1]["evidence"]
        entries.append(deepcopy(entries[0]))
        result = self.analyzed(rows, ledger=ledger)
        self.assertEqual(result["linked_rows"], [])
        self.assertEqual([i["code"] for i in result["review"]],
                         ["missing_claim", "ambiguous_passage", "missing_passage"])

    def test_existence_of_an_id_does_not_establish_support(self):
        for edit in ("metadata", "title", "assessment", "quote"):
            rows, ledger = self.example()
            source = ledger["sources"][0]
            entry = ledger["claims"][0]["evidence"][0]
            if edit == "metadata":
                source.update(access="abstract")
            elif edit == "title":
                source.update(title="Other edition")
            elif edit == "assessment":
                entry.update(assessment="contradicts")
            else:
                entry.pop("quote")
            with self.subTest(edit=edit):
                result = self.analyzed(rows, ledger=ledger)
                self.assertEqual(result["linked_rows"], [3, 4])
                self.assertIn({"code": "insufficient_evidence", "row": 2}, result["review"])
                self.assertNotIn("Other edition", str(result))

    def test_counts_cannot_borrow_a_numerator_or_denominator_from_another_passage(self):
        rows, ledger = self.example()
        rows[1].update(numerator="5", denominator="8")
        rows[2].update(numerator="5", denominator="14")
        issues = self.analyzed(rows, ledger=ledger)["review"]
        self.assertEqual(issues, [{"code": "count_mismatch", "row": 3}, {"code": "count_mismatch", "row": 4}])
        rows[0].update(status="text", numerator="", denominator="", finding="«Åtte av de opprinnelige 14»")
        issues = self.analyzed(rows, ledger=ledger)["review"]
        self.assertIn({"code": "finding_number_mismatch", "row": 2}, issues)
        self.assertIn({"code": "finding_quote_mismatch", "row": 2}, issues)

    def test_file_mode_requires_exact_passages_even_with_matching_recorded_counts(self):
        rows, ledger = self.example()
        files = [(key, SKILL / f"assets/ordliste-{key}.txt") for key in ("A1", "B3")]
        with self.assertRaisesRegex(ValueError, "ledger"):
            self.analyzed(rows, bindings=files)
        result = self.analyzed(rows, ledger=ledger, bindings=files)
        self.assertEqual((result["scope"], result["review"]), ("source_files", []))
        self.assertEqual(result["linked_rows"], [2, 3, 4])
        partial = self.analyzed(rows, ledger=ledger, bindings=files[1:])
        self.assertEqual(partial["linked_rows"], [3, 4])
        changed = self.path.with_suffix(".txt")
        changed.write_text(files[1][1].read_text(encoding="utf-8").replace("Fem av", "Fire av"), encoding="utf-8")
        result = self.analyzed(rows, ledger=ledger, bindings=[files[0], ("B3", changed)])
        self.assertEqual(result["linked_rows"], [2, 3])
        self.assertIn({"code": "check_source_file", "row": 4}, result["review"])
        self.assertNotIn("Fire av", str(result))

    def test_markdown_keeps_each_measurement_and_never_uses_ledger_text_as_a_result(self):
        raw, ledger = self.example()
        self.loaded(raw)
        rows, summary = matrix.analyze(self.log, self.path, ledger=ledger)
        for lang, heading, scope in (("nb", "Studie", "Sitater"), ("nn", "Studie", "Sitat"),
                                     ("en", "Study", "Recorded quotations")):
            body = matrisetekst.markdown(rows, summary, lang)
            self.assertEqual(body.count(f"## {heading} kurs1"), 1)
            for token in (scope, "9/14", "8/14", "5/8", "B3 · Metode s. 4", "bruk2", "2, 4"):
                self.assertIn(token, body)
            self.assertNotIn("studentene svarte", body)
            self.assertNotIn("14/22", body)

    def test_markdown_marks_pending_rows_and_contains_multiline_markup_in_one_cell(self):
        a, b = self.completed()
        a.update(status="text", numerator="", denominator="", finding="a|b\n![x](local) <img> *x* \x60data\x60")
        b.update(status="unclear", numerator="", denominator="")
        self.loaded([a, b])
        rows, summary = matrix.analyze(self.log, self.path)
        body = matrisetekst.markdown(rows, summary, "en")
        self.assertIn("Open checks · 1", body)
        self.assertIn("Unclear", body)
        self.assertIn(r"a\|b \!\[x\]\(local\) &lt;img&gt; \*x\*", body)
        self.assertEqual(len([line for line in body.splitlines() if line.startswith("|")]), 4)

    def test_one_aggregate_must_not_be_assigned_to_several_studies_without_review(self):
        rows, ledger = self.example()
        self.log["records"][0]["study_ids"].append("kurs2")
        other = dict(rows[0], study_id="kurs2", version=self.completed()[2]["version"], claim_id="new_id")
        claim = deepcopy(ledger["claims"][0])
        claim["id"] = "new_id"
        ledger["claims"].append(claim)
        result = self.analyzed([*rows, other], ledger=ledger)
        self.assertEqual(result["linked_rows"], [2, 3, 4, 5])
        self.assertEqual(result["review"], [{"code": "shared_result", "rows": [2, 5]}])
        self.assertNotIn("studenter", str(result))

        # One report can still contribute distinct passages for distinct studies.
        other.update(numerator="4", denominator="7", location="Tabell 3")
        claim["text"] = "I andre kurs oppga 4 av 7 bruk."
        claim["evidence"][0].update(location="Tabell 3", quote="I andre kurs oppga 4 av 7 bruk.")
        self.assertEqual(self.analyzed([*rows, other], ledger=ledger)["review"], [])

    def test_export_names_unconfirmed_rows_without_copying_ledger_passages(self):
        raw, ledger = self.example()
        raw[0].update(numerator="2", group="")
        self.loaded(raw)
        files = [("A1", SKILL / "assets/ordliste-A1.txt")]
        rows, summary = matrix.analyze(self.log, self.path, ledger=ledger, bindings=files)
        for lang, unconfirmed in (("en", "Quotation unconfirmed"), ("nb", "Sitatet er ikke"),
                                  ("nn", "Sitatet er ikkje")):
            body = matrisetekst.markdown(rows, summary, lang)
            self.assertEqual(body.count(unconfirmed), 2)
            self.assertNotIn("opprinnelige", body)
            self.assertIn("group", body)
        self.assertIn("Row 2 · Check the numerator", matrisetekst.markdown(rows, summary, "en"))

    def test_empty_matrix_identifies_the_missing_studies_and_has_no_fabricated_table(self):
        self.loaded([])
        rows, summary = matrix.analyze(self.log, self.path)
        body = matrisetekst.markdown(rows, summary, "en")
        self.assertIn("Missing study and report link · kurs1 · A1", body)
        self.assertIn("Missing study and report link · kurs1 · B3", body)
        self.assertNotIn("## Study", body)
