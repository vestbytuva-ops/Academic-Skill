"""Check DOI plans and provider metadata using fictional, offline records."""

import json
import subprocess
import sys
import unittest
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/academic-skill/scripts"
with patch.object(sys, "path", [str(SCRIPTS), *sys.path]):
    import doidata as metadata
    import sjekk_doi as doi


class DoiPlan(unittest.TestCase):
    def setUp(self):
        self.items = [
            {"id": 1, "DOI": "https://doi.org/10.0000/R%28a%29?utm_source=discard"},
            {"id": "B", "DOI": "doi: 10.0000/r(a)"},
            {"id": "C", "title": "Private", "note": "Private"},
            {"id": "C", "DOI": "wrong"},
        ]

    def test_plan_retains_coverage_and_deduplicates_requests(self):
        original = deepcopy(self.items)
        result = doi.plan(self.items)
        self.assertEqual(result["unique_dois"], ["10.0000/r(a)"])
        self.assertEqual([row.get("status") for row in result["entries"]],
                         [None, None, "missing_doi", "invalid_doi"])
        self.assertIn("Repeated ID in entries 3, 4", result["bibliography_review"])
        self.assertEqual(self.items, original)
        self.assertNotIn("Private", str(result))

    def test_only_selected_identifiers_are_planned(self):
        rows = doi.plan(self.items, ["B"])["entries"]
        self.assertEqual(rows, [{"entry": 2, "id": "B", "doi": "10.0000/r(a)"}])
        self.assertEqual(doi.plan(self.items, ["C"])["unique_dois"], [])
        with self.assertRaisesRegex(ValueError, "not found"):
            doi.plan(self.items, ["unlisted"])

    def test_cli_defaults_to_a_local_plan_even_with_a_doi(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "list.json"
            path.write_text(json.dumps(self.items[:1]), encoding="utf-8")
            output = subprocess.check_output([sys.executable, "-S", str(SCRIPTS / "sjekk_doi.py"), str(path)])
            self.assertEqual(json.loads(output)["scope"], "plan")


def crossref_item():
    return {
        "DOI": "10.0000/TRIAL", "title": ["Reading schedules"],
        "issued": {"date-parts": [[2021, 2]]},
        "published-print": {"date-parts": [[2021]]},
        "published-online": {"date-parts": [[2020, 12, 1]]},
        "created": {"date-parts": [[2019]]},
        "author": [{"family": "Håvik", "given": "Liv"}, {"name": "Reading Group"}],
    }


class Crossref(unittest.TestCase):
    def test_distinguishes_print_and_online_years_from_other_events(self):
        item = crossref_item()
        work = metadata.crossref({"message-type": "work", "status": "ok", "message": item})
        self.assertEqual(work, metadata.crossref(item))
        self.assertEqual(work.doi, "10.0000/trial")
        self.assertEqual(work.years, (2020, 2021))
        self.assertEqual(work.title, "Reading schedules")
        self.assertEqual(work.authors, (metadata.Author("Håvik", "Liv"), metadata.Author(literal="Reading Group")))

    def test_does_not_invent_missing_metadata_or_dates(self):
        blank = metadata.crossref({"DOI": "10.0000/empty", "issued": {"date-parts": [[]]}})
        self.assertEqual((blank.years, blank.title, blank.authors), ((), "", ()))
        for invalid in (True, 50, 2020.5, "Jan", "not a date"):
            self.assertIsNone(metadata.first_year({"date-parts": [[invalid]]}))

    def test_api_errors_and_multiple_records_are_not_single_works(self):
        for raw in ([{}], {}, {"message": crossref_item(), "status": "error"},
                    {"message-type": "work-list", "status": "ok", "message": {}},
                    {"DOI": "bad"}, dict(crossref_item(), author="not a list")):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                metadata.crossref(raw)


def openalex_item():
    return {
        "doi": "https://doi.org/10.0000/Trial", "title": "Reading schedules", "publication_year": 2020,
        "authorships": [
            {"raw_author_name": "L. Håvik", "author": {"display_name": "Liv Håvik"}},
            {"author": {"display_name": "Reading Group"}},
        ],
        "is_retracted": False, "is_pulled": False,
    }


class OpenAlex(unittest.TestCase):
    def test_prefers_byline_then_display_name_without_splitting_names(self):
        item = openalex_item()
        work = metadata.openalex(item)
        self.assertEqual(work.doi, "10.0000/trial")
        self.assertEqual(work.years, (2020,))
        self.assertEqual([author.literal for author in work.authors], ["L. Håvik", "Reading Group"])
        self.assertEqual(work.title, metadata.crossref(crossref_item()).title)
        self.assertFalse(work.truncated)

    def test_missing_truncated_and_malformed_authorships(self):
        item = openalex_item()
        for info in ({"is_authors_truncated": True}, {"authors_count": 125}):
            self.assertTrue(metadata.openalex(dict(item, **info)).truncated)
        authorships = [{"author": None}, {"raw_author_name": "Liu Si"}]
        result = metadata.openalex(dict(item, authorships=authorships))
        self.assertEqual([a.literal for a in result.authors], ["", "Liu Si"])
        for info in ({"is_authors_truncated": "false"}, {"authorships": [{}, None]}, {"doi": None}):
            with self.subTest(info=info), self.assertRaises(ValueError):
                metadata.openalex(dict(item, **info))


class PublicationNotices(unittest.TestCase):
    def test_notice_is_not_itself_the_retracted_paper(self):
        item = crossref_item()
        changes = [{"DOI": "10.0000/r", "type": "retraction", "source": source}
                   for source in ("publisher", "retraction-watch")]
        item["updated-by"] = changes
        self.assertEqual(metadata.crossref(item).notices, (
            {"relation": "updated_by", "kind": "retraction", "doi": "10.0000/r",
             "sources": ["publisher", "retraction-watch"]},
        ))
        item["update-to"] = item.pop("updated-by")
        self.assertEqual(metadata.crossref(item).notices[0]["relation"], "updates")

    def test_corrections_and_unidentified_events_are_preserved(self):
        item = crossref_item()
        item["updated-by"] = [{"type": "correction"}, {"type": "expression-of-concern"}, {}]
        kinds = [x["kind"] for x in metadata.crossref(item).notices]
        self.assertEqual(kinds, ["correction", "expression-of-concern", "unspecified"])

    def test_retracted_pulled_and_linked_notices_are_distinct(self):
        item = openalex_item()
        self.assertFalse(metadata.openalex(item).notices)
        item["is_pulled"] = True
        item["pull_notice_works"] = [{"link_type": "withdrawal", "id": "https://openalex.org/W123"}]
        self.assertEqual(metadata.openalex(item).notices, (
            {"relation": "flag", "kind": "is_pulled"},
            {"relation": "linked_notice", "kind": "withdrawal", "id": "https://openalex.org/W123"},
        ))
        item["is_retracted"] = True
        self.assertEqual(metadata.openalex(item).notices[0]["kind"], "is_retracted")
        del item["is_retracted"]
        self.assertIn("no_retraction_field", [x["kind"] for x in metadata.openalex(item).notices])
        with self.assertRaises(ValueError):
            metadata.openalex(dict(item, is_retracted="false"))


def csl_item():
    return {
        "DOI": "doi:10.0000/trial", "id": "study", "title": "Reading schedules",
        "issued": {"date-parts": [[2020]]},
        "author": [{"family": "Håvik", "given": "Liv"}, {"literal": "Reading Group"}],
    }


class FieldChecks(unittest.TestCase):
    def test_correct_doi_with_changed_title_and_non_publication_year(self):
        entry = csl_item()
        work = metadata.crossref(crossref_item())
        for value in (2020, "2021"):
            entry["issued"]["date-parts"][0][0] = value
            self.assertEqual(metadata.compare(entry, work)["fields"]["year"], "match")
        entry.update(title="Reading outcomes", issued={"date-parts": [[2019]]})
        fields = metadata.compare(entry, work)["fields"]
        self.assertEqual((fields["title"], fields["year"]), ("different", "different"))
        with self.assertRaisesRegex(ValueError, "another DOI"):
            metadata.compare(dict(entry, DOI="10.0000/wrong"), work)

    def test_missing_is_distinct_from_different_and_invalid_dates_are_not_guessed(self):
        entry = csl_item()
        del entry["issued"]
        blank = metadata.crossref({"DOI": "10.0000/trial"})
        result = metadata.compare(entry, blank)["fields"]
        self.assertEqual((result["title"], result["year"]), ("missing_registry", "missing_both"))
        self.assertEqual(metadata.compare(entry, metadata.openalex(openalex_item()))["fields"]["year"],
                         "missing_local")

    def test_only_conflicting_or_missing_local_titles_include_a_bounded_registry_title(self):
        work = metadata.crossref(crossref_item())
        self.assertNotIn("registry_title", metadata.compare(csl_item(), work))
        for title in ("Private draft", ""):
            result = metadata.compare(dict(csl_item(), title=title), work)
            self.assertEqual(result["registry_title"], "Reading schedules")
            self.assertNotIn("Private draft", json.dumps(result))
        long = metadata.crossref(dict(crossref_item(), title=["A" * 800]))
        result = metadata.compare(csl_item(), long)
        self.assertEqual(result["registry_title"], "A" * 512)
        self.assertTrue(result["registry_title_truncated"])

    def test_title_normalization_preserves_meaningful_symbols(self):
        key = metadata.title_key
        self.assertEqual(key("  <i>Åpne</i>\tA &amp; B."), key("A\u030apne a & B"))
        for other in ("Group +5", "Group 5", "Group −6"):
            self.assertNotEqual(key("Group −5"), key(other))

    def test_order_corporate_authors_and_byline_initials(self):
        entry = csl_item()
        for work in (metadata.crossref(crossref_item()), metadata.openalex(openalex_item())):
            self.assertEqual(metadata.compare(entry, work)["fields"]["authors"], "match")
            switched = dict(entry, author=entry["author"][::-1])
            result = metadata.compare(switched, work)
            self.assertEqual(result["fields"]["authors"], "different")
            self.assertEqual(result["author_review_positions"], [1, 2])
            shortened = dict(entry, author=entry["author"][:1])
            result = metadata.compare(shortened, work)
            self.assertEqual(result["fields"]["authors"], "different")
            self.assertEqual((result["local_author_count"], result["registry_author_count"]), (1, 2))
            self.assertEqual(result["author_review_positions"], [2])
            longer = dict(entry, author=entry["author"] + [{"literal": "Working Group"}])
            self.assertEqual(metadata.compare(longer, work)["author_review_positions"], [3])

    def test_compound_names_initials_and_incomplete_openalex_results(self):
        local = metadata.Author("de la Cruz", "María Elena")
        for name in ("M. E. de la Cruz", "de la Cruz, María E.", "María Elena de la Cruz"):
            self.assertTrue(metadata.compare_author(local, metadata.Author(literal=name)))
        self.assertFalse(metadata.compare_author(local, metadata.Author("de la Cruz", "Marta Elena")))
        self.assertFalse(metadata.compare_author(local, metadata.Author(literal="A. E. de la Cruz")))
        self.assertIsNone(metadata.compare_author(local, metadata.Author(literal="María de la Cruz")))
        work = metadata.openalex(dict(openalex_item(), is_authors_truncated=True))
        self.assertEqual(metadata.compare(csl_item(), work)["fields"]["authors"], "incomplete")


class LocalSnapshots(unittest.TestCase):
    def test_conflicting_evidence_stays_visible(self):
        items = [csl_item()]
        oa = dict(openalex_item(), is_retracted=True, title="Another work")
        snapshots = {
            "crossref": metadata.index_records("crossref", [[crossref_item()]]),
            "openalex": metadata.index_records("openalex", [oa]),
        }
        result = doi.compare_rows(doi.plan(items), items, snapshots)
        self.assertEqual(result["scope"], "metadata")
        self.assertEqual(result["review"], [
            "Reference 1, openalex: title different", "Reference 1, openalex: flag is_retracted",
        ])
        self.assertEqual(result["entries"][0]["checks"]["crossref"]["fields"]["title"], "match")

    def test_does_not_accept_two_snapshots_of_the_same_work(self):
        item = crossref_item()
        with self.assertRaisesRegex(ValueError, "Repeated DOI"):
            metadata.index_records("crossref", [item, [dict(item, DOI="10.0000/trial")]])

    def test_absent_snapshot_is_not_a_registry_rejection(self):
        items = [csl_item()]
        result = doi.compare_rows(doi.plan(items), items, {"openalex": {}})
        self.assertEqual(result["review"], ["Reference 1, openalex: not_in_snapshot"])

    def test_cli_does_not_echo_private_fields_or_overwrite_files(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            ref = root / "list.json"
            cr = root / "cr.json"
            oa = root / "oa.json"
            for path, data in ((ref, [dict(csl_item(), note="private")]), (cr, crossref_item()),
                               (oa, [dict(openalex_item(), abstract="private")])):
                path.write_text(json.dumps(data), encoding="utf-8")
            before = {p: p.read_bytes() for p in root.iterdir()}
            args = [sys.executable, "-S", str(SCRIPTS / "sjekk_doi.py"), str(ref),
                    "--crossref", str(cr), "--openalex", str(oa)]
            result = subprocess.run(args, cwd=root, encoding="utf-8", capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            report = json.loads(result.stdout)
            self.assertEqual(report["review"], [])
            self.assertEqual(report["offline"], ["crossref", "openalex"])
            self.assertNotIn("private", result.stdout)
            self.assertEqual({p: p.read_bytes() for p in root.iterdir()}, before)


class OnlineChoice(unittest.TestCase):
    def test_no_network_without_explicit_selection(self):
        with patch.object(doi.doioppslag, "fetch") as fetch:
            doi.audit([csl_item()])
            doi.audit([csl_item()], offline={"crossref": {}})
            fetch.assert_not_called()

    def test_a_single_id_sends_only_that_doi_to_the_chosen_service(self):
        items = [csl_item(), {"id": "other", "DOI": "10.0000/private", "title": "Private"}]
        work = metadata.crossref(crossref_item())
        with patch.object(doi.doioppslag, "fetch", return_value={work.doi: work}) as fetch:
            result = doi.audit(items, only=["study"], online=["crossref", "crossref"])
            fetch.assert_called_once_with("crossref", ["10.0000/trial"])
            self.assertEqual(result["review"], [])
            self.assertNotIn("private", json.dumps(result).lower())
            self.assertIn("lookup_started_utc", result)

    def test_invalid_requests_do_not_partially_disclose_identifiers(self):
        cases = [
            ([csl_item()], {"only": ["absent"]}),
            ([csl_item(), csl_item()], {"only": ["study"]}),
            ([csl_item()], {"offline": {"crossref": {}}}),
            ([csl_item(), dict(csl_item(), author=[42])], {}),
        ]
        for items, options in cases:
            with self.subTest(options=options), patch.object(doi.doioppslag, "fetch") as fetch:
                with self.assertRaises(ValueError):
                    doi.audit(items, online=["crossref"], **options)
                fetch.assert_not_called()

    def test_preview_and_requests_exclude_ambiguous_identifiers_and_their_query_data(self):
        manual = {"id": "m", "DOI": "10.0000/article?secret=value"}
        items = [manual, csl_item(), {"id": "e", "DOI": "10.0000/../secret"}]
        plan = doi.plan(items)
        self.assertEqual(plan["unique_dois"], ["10.0000/trial"])
        self.assertEqual(plan["entries"][0]["status"], "manual_doi")
        self.assertNotIn("secret", json.dumps(plan))
        with patch.object(doi.doioppslag, "fetch", return_value={}) as fetch:
            result = doi.audit([manual], online=["openalex"])
            fetch.assert_not_called()
            self.assertNotIn("lookup_started_utc", result)
            self.assertEqual(result["summary"]["incomplete"], 1)
            result = doi.audit(items, online=["crossref"])
            fetch.assert_called_once_with("crossref", plan["unique_dois"])
            self.assertNotIn("secret", json.dumps(result))

    def test_one_unavailable_service_does_not_erase_another_result(self):
        work = metadata.crossref(crossref_item())
        with patch.object(doi.doioppslag, "fetch", return_value={work.doi: "rate_limited"}):
            result = doi.audit([csl_item()], online=["openalex"], offline={"crossref": {work.doi: work}})
        self.assertEqual(result["review"], ["Reference 1, openalex: rate_limited"])
        self.assertEqual(result["entries"][0]["checks"]["crossref"]["status"], "compared")


class Summary(unittest.TestCase):
    def test_counts_originals_and_notices_once_even_with_several_flags(self):
        first = crossref_item()
        first["updated-by"] = [{"DOI": "10.0000/new", "type": "retraction"}]
        second = dict(crossref_item(), DOI="10.0000/new")
        second["update-to"] = [{"DOI": first["DOI"], "type": "retraction"}]
        original = dict(openalex_item(), is_retracted=True, is_pulled=True)
        refs = [csl_item(), dict(csl_item(), id="notice", DOI="10.0000/new"), {"id": "missing"}]
        registries = {"crossref": metadata.index_records("crossref", [[first, second]]),
                      "openalex": metadata.index_records("openalex", [original])}
        result = doi.audit(refs, offline=registries)
        self.assertEqual(result["summary"], {
            "selected": 3, "compared_all": 1, "incomplete": 2, "field_discrepancies": 0,
            "retraction_signals": 1, "update_notices": 1,
        })

    def test_unrelated_rows_cannot_change_the_result_for_a_selected_reference(self):
        refs = [{"id": "other", "DOI": "bad"}, csl_item(), {"id": "other"}]
        records = metadata.index_records("crossref", [crossref_item()])
        result = doi.audit(refs, only=["study"], offline={"crossref": records})
        self.assertEqual(result["entries"][0]["entry"], 2)
        self.assertEqual(result["bibliography_review"], [])
        self.assertEqual(result["summary"]["selected"], 1)
        self.assertFalse(result["review"])
