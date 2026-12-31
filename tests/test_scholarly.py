"""Offline checks for the same request shapes as the optional public metadata search."""
from io import BytesIO
import json
import subprocess
from unittest.mock import Mock
from urllib.error import HTTPError
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/academic-skill/scripts"
with patch.object(sys, "path", [str(SCRIPTS), *sys.path]):
    import scholarly_index as index
    import scholarly_fetch as fetch
    import scholarly_ledger as ledger
    import scholarly_search as cli
    import dybdesok


def request(provider="crossref", **extra):
    return {"id": "Q1", "provider": provider, "query": "læring & feedback", **extra}


class Requests(unittest.TestCase):
    def test_request_has_only_public_fields_and_real_filter_syntax(self):
        plan = index.prepare(request(pages=3, page_size=4, targets=["Secret"], **{
            "from": "2014-01-01", "until": "2021-12-31"}))
        url = index.endpoint(plan, 3)
        self.assertNotIn("Secret", url)
        self.assertTrue(url.startswith(index.CROSSREF + "?"))
        params = parse_qs(urlsplit(url).query)
        self.assertEqual(params["offset"], ["8"])
        self.assertEqual(params["sort"], ["score"])
        self.assertEqual(params["query.bibliographic"], ["læring & feedback"])
        self.assertEqual(params["filter"], ["from-pub-date:2014-01-01,until-pub-date:2021-12-31"])
        del plan["field"]
        plan["provider"] = "europepmc"
        url = index.endpoint(plan, 2, cursor="a+b&x=1")
        params = parse_qs(urlsplit(url).query)
        self.assertEqual(params["cursorMark"], ["a+b&x=1"])
        self.assertEqual(params["query"], ["(læring & feedback) AND FIRST_PDATE:[2014-01-01 TO 2021-12-31]"])
        self.assertNotIn("x", params)

    def test_bibliography_and_citing_records_have_distinct_fixed_routes(self):
        for purpose, route in (("forward", "citations"), ("backward", "references")):
            plan = {"id": "Q2", "provider": "europepmc", "seed": "S1", "purpose": purpose,
                    "record": "MED:24760141", "pages": 2}
            url = index.endpoint(plan, 2)
            self.assertTrue(url.startswith(index.EPMC + "MED/24760141/" + route + "?"))
            self.assertEqual(parse_qs(urlsplit(url).query)["page"], ["2"])
            for overrides in ({"record": "../other"}, {"query": "secret"}, {"provider": "crossref"}):
                with self.assertRaises(ValueError):
                    index.endpoint({**plan, **overrides})

    def test_ambiguous_or_excessive_plans_fail_before_transport(self):
        for overrides in ({"pages": True}, {"pages": 5}, {"page_size": 0}, {"page_size": 21},
                          {"provider": "arbitrary"}, {"url": "other"}, {"until": "2021-02-29"},
                          {"targets": ["x", "x"]}, {"field": "url"}, {"query": "a@example.org"},
                          {"query": "https://example.org"}, {"query": "token=secret"},
                          {"query": "C:\\Users\\file"}, {"query": "name\nother"}, {"query": "12345678901"}):
            with self.subTest(values=overrides), self.assertRaises(ValueError):
                index.endpoint(request(**overrides))
        with self.assertRaises(ValueError):
            index.endpoint(request(), page=2)

def cross_response(rows, hits=None):
    return {"status": "ok", "message": {"total-results": len(rows) if hits is None else hits, "items": rows}}


class IndexPages(unittest.TestCase):
    def test_crossref_marks_versions_and_update_direction_without_importing_abstracts(self):
        payload = cross_response([{
            "DOI": "10.1234/ABC", "title": ["A title"], "abstract": "Do not import this abstract",
            "relation": {"is-preprint-of": [{"id-type": "doi", "id": "10.1234/Article"}]},
            "update-to": [{"DOI": "10.1234/Previous", "type": "correction", "source": "publisher"}],
        }])
        page, cursor = index.parse_page(index.prepare(request()), payload)
        self.assertIsNone(cursor)
        record = page["records"][0]
        self.assertEqual(record["doi"], "10.1234/abc")
        self.assertEqual(record["relations"], [
            {"kind": "is-preprint-of", "doi": "10.1234/article"},
            {"direction": "updates", "kind": "correction", "doi": "10.1234/previous"},
        ])
        self.assertNotIn("abstract", str(page))

    def test_unmatched_references_and_unidentifiable_rows_are_visible_in_coverage(self):
        plan = {"provider": "europepmc", "purpose": "backward", "page_size": 3}
        data = {"hitCount": 41, "referenceList": {"reference": [
            {"doi": "10.1234/ABC", "match": "N"}, {"source": "MED", "id": "23"},
            {"title": "No identifier", "authorString": "Sensitive field"}]}}
        page, _ = index.parse_page(plan, data)
        self.assertEqual((page["hits"], page["returned"], len(page["records"])), (41, 3, 2))
        self.assertNotIn("title", page["records"][0])
        self.assertEqual(page["records"][1]["europepmc"], "MED:23")
        self.assertNotIn("Sensitive", str(page))

    def test_no_results_distinguished_from_an_unusable_response(self):
        plan = index.prepare(request("europepmc"))
        self.assertEqual(index.parse_page(plan, {"hitCount": 0})[0]["records"], [])
        for response in ({}, {"hitCount": False}, {"hitCount": 1}, {"hitCount": -1},
                         {"hitCount": 0, "nextCursorMark": []},
                         {"hitCount": 0, "resultList": {"result": [{"id": 1}]}}):
            with self.assertRaises(ValueError):
                index.parse_page(plan, response)
        with self.assertRaises(ValueError):
            index.parse_page(index.prepare(request()), {"status": "error", "message": "private"})

def http_body(content):
    stream = BytesIO(content)
    stream.status = 200
    return stream


class PublicTransport(unittest.TestCase):
    def run_page(self, events):
        self.client = Mock()
        self.client.open.side_effect = events
        self.wait = Mock()
        return fetch.fetch_page(request(), 1, "*", opener=self.client, wait=self.wait)

    def test_backoff_respects_retry_after_without_infinite_waiting(self):
        response, trace = self.run_page([
            HTTPError("url", 429, "message", {"Retry-After": "4"}, BytesIO()),
            TimeoutError("local name"),
            http_body(b'{"value": 1}'),
        ])
        self.assertEqual(response, {"value": 1})
        self.assertEqual(trace, ["http_429", "network_error", "http_200"])
        self.assertEqual([call.args[0] for call in self.wait.call_args_list], [4, 2])
        self.assertEqual(self.client.open.call_count, 3)
        for call in self.client.open.call_args_list:
            req = call.args[0]
            self.assertEqual(req.get_method(), "GET")
            self.assertIsNone(req.get_header("Authorization"))
            self.assertTrue(req.full_url.startswith(index.CROSSREF + "?"))
            self.assertGreater(call.kwargs["timeout"], 0)

    def test_redirect_denials_and_long_waits_stop_without_sending_again(self):
        for code in (301, 302, 400, 401, 403, 404, 429, 503):
            failure = HTTPError("private URL", code, "private", {"Retry-After": "120"}, BytesIO())
            data, events = self.run_page([failure])
            self.assertIsNone(data)
            self.assertEqual(events[0], f"http_{code}")
            self.assertNotIn("private", str(events))
            self.assertEqual(self.client.open.call_count, 1)
            self.wait.assert_not_called()

    def test_payload_budget_duplicate_fields_and_invalid_constants(self):
        for body, result in ((b">" * (fetch.MAX_BYTES + 1), "response_too_large"),
                             (b'{"x":1,"x":2}', "invalid_json"), (b'{"x":NaN}', "invalid_json"),
                             (b"\xff", "invalid_json"), (b"<html>Login</html>", "invalid_json")):
            data, trace = self.run_page([http_body(body)])
            self.assertIsNone(data)
            self.assertEqual(trace, [result])
        data, trace = self.run_page([TimeoutError("name")] * 3)
        self.assertEqual(trace, ["network_error"] * 3)
        self.assertEqual(self.wait.call_count, 2)

def mock_page(data):
    return data, ["http_200"]


class Coverage(unittest.TestCase):
    def test_opt_in_requires_an_explicit_boolean_and_stops_at_the_limit(self):
        client = Mock(return_value=mock_page(cross_response([{"DOI": "10.1234/example"}], 15)))
        plan = request(page_size=1)
        for option in (False, 1, "yes", None):
            result = fetch.collect(plan, live=option, fetch=client)
            self.assertNotIn("date", result)
            self.assertEqual(result["stop"], "planned")
        client.assert_not_called()
        result = fetch.collect(plan, live=True, fetch=client)
        self.assertEqual(result["stop"], "page_limit")
        client.assert_called_once()

    def test_partial_failure_preserves_first_page_and_failed_attempt(self):
        client = Mock(side_effect=[mock_page(cross_response([{"DOI": "10.1234/a"}], 3)), (None, ["http_403"])])
        wait = Mock()
        result = fetch.collect(request(page_size=1, pages=4), live=True, fetch=client, wait=wait)
        self.assertEqual(result["failure"], {"page": 2, "events": ["http_403"]})
        self.assertEqual(result["pages"][0]["records"][0]["doi"], "10.1234/a")
        wait.assert_called_once()
        self.assertEqual(client.call_count, 2)

    def test_ignored_offsets_and_changing_hit_counts_are_visible(self):
        first = mock_page(cross_response([{"DOI": "10.1234/a"}], 3))
        for second, stop in ((first, "blocked"), (mock_page(cross_response([{"DOI": "10.1234/b"}], 5)),
                                                 "total_changed"), (mock_page(cross_response([], 3)), "short_page")):
            client = Mock(side_effect=[first, second])
            result = fetch.collect(request(page_size=1, pages=4), live=True, fetch=client, wait=Mock())
            self.assertEqual(result["stop"], stop)
            self.assertEqual(client.call_count, 2)

    def test_cursor_only_and_no_remote_next_page_url(self):
        def page(ident, cursor):
            return mock_page({"hitCount": 3, "nextCursorMark": cursor, "nextPageUrl": "https://example.invalid",
                              "resultList": {"result": [{"id": ident, "source": "MED"}]}})
        client = Mock(side_effect=[page(1, "abc+2"), page(2, "abc+2")])
        result = fetch.collect(request("europepmc", page_size=1, pages=3), live=True, fetch=client, wait=Mock())
        self.assertEqual(client.call_args.args[2], "abc+2")
        self.assertEqual(result["stop"], "missing_or_repeated_cursor")
        self.assertNotIn("https:", str(result))

    def test_europe_pmc_must_echo_the_requested_seed_or_query_when_present(self):
        plan = {"provider": "europepmc", "id": "Q", "purpose": "forward", "seed": "A", "record": "MED:12"}
        for item in (plan, request("europepmc")):
            client = Mock(return_value=mock_page({"hitCount": 0, "request": {"id": "44", "source": "MED"}}))
            result = fetch.collect(item, live=True, fetch=client)
            self.assertIn("invalid_page", result["failure"]["events"])
            self.assertEqual(result["pages"], [])

class IndexMatching(unittest.TestCase):
    def test_doi_case_and_multiple_index_routes_reuse_the_read_source(self):
        existing = [{"id": "Original", "locator": "https://doi.org/10.1234/Study", "role": "primary",
                     "origins": ["TrialA"], "access": "full-text", "title": "Published name"}]
        results = [{"title": "Index title", "doi": "10.1234/study", "europepmc": "MED:1", "relations": []},
                   {"europepmc": "MED:1", "relations": []}]
        updated, found, conflicts = ledger.merge_candidates(existing, results, "Q")
        self.assertEqual((len(updated), found, conflicts), (1, ["Original"], []))
        self.assertNotIn("europepmc", existing[0])
        self.assertEqual(updated[0]["title"], "Published name")
        self.assertEqual(updated[0]["origins"], ["TrialA"])
        self.assertEqual(updated[0]["access"], "full-text")

    def test_equal_titles_are_not_identity_and_conflicting_accessions_are_flagged(self):
        data = [{"title": "Trial", "doi": "10.1234/a", "europepmc": "MED:1", "relations": []},
                {"title": "Trial", "doi": "10.1234/b", "relations": []},
                {"doi": "10.1234/b", "europepmc": "MED:1", "relations": []},
                {"doi": "10.1234/c", "europepmc": "MED:1", "relations": []}]
        rows, found, conflicts = ledger.merge_candidates([], data, "Q")
        self.assertEqual((found, conflicts), (["Q.1", "Q.2"], [3, 4]))
        self.assertTrue(all((s["role"], s["access"], s["origins"]) == ("lead", "metadata", []) for s in rows))
        self.assertEqual(rows[0]["locator"], "https://doi.org/10.1234/a")

    def test_a_version_chain_is_a_review_group_not_three_confirmations(self):
        results = [{"doi": "10.1234/" + key, "relations": [{"kind": relation, "doi": "10.1234/" + related}]}
                   for key, related, relation in [("a", "b", "is-preprint-of"), ("b", "c", "has-version"),
                                                   ("c", "b", "is-version-of"), ("d", "c", "correction")]]
        rows, found, _ = ledger.merge_candidates([], results, "S")
        self.assertEqual(ledger.version_groups(rows), [["S.1", "S.2", "S.3"]])
        self.assertEqual(len(found), 4)
        self.assertTrue(all(not row["origins"] for row in rows))

class LedgerIntegration(unittest.TestCase):
    def setUp(self):
        self.data = {"question": "Private coursework", "claims": [{"id": "Effect", "text": "Hypothesis"}]}
        self.plan = request(page_size=2, pages=3, targets=["Effect"], purpose="challenge")

    def test_only_identical_plans_can_be_completed_and_no_access_is_inferred(self):
        plan = ledger.integrate(self.data, fetch.collect(self.plan))
        self.assertEqual(plan["searches"][0]["status"], "planned")
        self.assertNotIn("searches", self.data)
        with self.assertRaisesRegex(ValueError, "identical"):
            ledger.base_ledger(plan, dict(self.plan, query="changed"))
        client = Mock(return_value=mock_page(cross_response([{"DOI": "10.1234/study"}])))
        log = ledger.integrate(plan, fetch.collect(self.plan, live=True, fetch=client))
        self.assertEqual(len(log["searches"]), 1)
        self.assertNotIn("screened", log["searches"][0])
        review = dybdesok.investigate(log)
        self.assertEqual(review["claims"][0]["unassessed"], ["Q1.1"])
        self.assertEqual(review["rounds"][0]["new_origins"], [])
        self.assertNotIn("Private", str(client.call_args))
        with self.assertRaises(ValueError):
            ledger.base_ledger(log, self.plan)

    def test_unknown_targets_and_wrong_direction_seed_fail_before_collection(self):
        with self.assertRaisesRegex(ValueError, "target"):
            ledger.base_ledger(self.data, request(targets=["Wrong"]))
        source = {"id": "Anchor", "title": "Paper", "role": "lead", "access": "metadata",
                  "locator": "https://europepmc.org/article/MED/23", "europepmc": "MED:23"}
        plan = {"provider": "europepmc", "purpose": "forward", "id": "Q2", "seed": "Anchor", "record": "MED:23"}
        self.data["sources"] = [source]
        with self.assertRaisesRegex(ValueError, "seed"):
            ledger.base_ledger(self.data, plan)
        source["supplied"] = True
        with self.assertRaisesRegex(ValueError, "seed"):
            ledger.base_ledger(self.data, dict(plan, record="MED:99"))
        client = Mock(return_value=mock_page({"hitCount": 0, "citationList": {"citation": []}}))
        log = ledger.integrate(self.data, fetch.collect(plan, live=True, fetch=client))
        self.assertEqual(log["searches"][0]["found"], [])
        self.assertEqual(log["searches"][0]["seed"], "Anchor")

    def test_partial_results_are_counted_but_blocked_first_page_is_not_a_zero_result(self):
        failure = (None, ["http_403"])
        client = Mock(side_effect=[failure])
        blocked = ledger.integrate(self.data, fetch.collect(self.plan, live=True, fetch=client))
        row = blocked["searches"][0]
        self.assertEqual((row["status"], row["reason"]), ("blocked", "http_403"))
        self.assertFalse(set(row) & {"found", "screened", "hits"})
        client = Mock(side_effect=[mock_page(cross_response([{"DOI": "10.1234/abc"}, {}], 40)), failure])
        result = fetch.collect(self.plan, live=True, fetch=client, wait=Mock())
        row = ledger.integrate(self.data, result)["searches"][0]
        self.assertEqual((row["hits"], row["found"]), (40, ["Q1.1"]))
        self.assertEqual((row["retrieval"]["unidentified"], row["retrieval"]["stop"]), (1, "blocked"))
        self.assertEqual(row["retrieval"]["failure"]["page"], 2)

class ReplayingSearches(unittest.TestCase):
    def setUp(self):
        self.client = Mock(return_value=mock_page(cross_response([{"DOI": "10.1234/a"}])))
        self.result = fetch.collect(request(), live=True, fetch=self.client)

    def test_identical_request_uses_the_original_date_and_no_transport(self):
        snapshot = fetch.snapshot(self.result)
        with patch.object(fetch, "build_opener", side_effect=AssertionError("unexpected network")):
            replay = fetch.replay(request(), snapshot)
            row = ledger.integrate({"question": "Private?"}, replay, replay=True)["searches"][0]
            self.assertEqual(row["date"], self.result["date"])
            self.assertTrue(row["retrieval"]["replay"])
        for change in ({"query": "different"}, {"page_size": 3}, {"provider": "europepmc"}, {"id": "Q2"}):
            with self.assertRaises(ValueError):
                fetch.replay(request(**change), snapshot)

    def test_rejects_corrupt_future_and_relabelled_records_even_with_a_new_digest(self):
        cache = fetch.snapshot(self.result)
        self.result["pages"][0]["records"][0]["doi"] = "bad value"
        with self.assertRaisesRegex(ValueError, "digest"):
            fetch.replay(request(), cache)
        with self.assertRaisesRegex(ValueError, "DOI"):
            fetch.replay(request(), fetch.snapshot(self.result))
        self.result["date"] = "9999-12-31"
        with self.assertRaisesRegex(ValueError, "Future"):
            fetch.replay(request(), fetch.snapshot(self.result))
        with self.assertRaises(ValueError):
            fetch.snapshot(fetch.collect(request()))

    def test_a_saved_denial_stays_a_denial(self):
        blocked = fetch.collect(request(), live=True, fetch=Mock(return_value=(None, ["http_429"])))
        replay = fetch.replay(request(), fetch.snapshot(blocked))
        self.assertEqual(replay["stop"], "blocked")

class PublicCommand(unittest.TestCase):
    def setUp(self):
        scratch = TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.folder = Path(scratch.name)
        self.plan, self.book, self.row, self.cache = (self.folder / file for file in
                                                      ("request.json", "private.json", "new.json", "cache.json"))
        cli.save(self.plan, request())
        cli.save(self.book, {"question": "private class", "claims": []})

    def test_plan_in_standard_library_only_outputs_no_terms_or_names(self):
        run = subprocess.run([sys.executable, "-S", "-B", str(SCRIPTS / "scholarly_search.py"),
                              self.plan, "--ledger", self.book, "--output", self.row],
                             cwd=self.folder, capture_output=True, check=True)
        self.assertEqual(json.loads(run.stdout)["status"], "planned")
        self.assertNotIn(b"private", run.stdout)
        self.assertEqual(json.loads(self.row.read_text(encoding="utf-8"))["searches"][0]["query"], request()["query"])
        self.assertNotIn("searches", json.loads(self.book.read_text(encoding="utf-8")))

    def test_live_and_cached_runs_share_the_same_source_ids_without_a_second_request(self):
        result = fetch.collect(request(), live=True, fetch=Mock(return_value=mock_page(cross_response([
            {"DOI": "10.1234/one", "title": ["Paper"]}]))))
        with patch.object(fetch, "collect", return_value=result) as service:
            first = cli.execute(self.plan, self.book, self.row, live=True, cache=self.cache)
            replay = self.folder / "replay.json"
            second = cli.execute(self.plan, self.book, replay, replay=self.cache)
            service.assert_called_once()
        self.assertEqual({**first, "replay": True}, second)
        self.assertEqual(cli.read_json(self.row)["sources"], cli.read_json(replay)["sources"])
        self.assertNotIn("private class", self.cache.read_text(encoding="utf-8"))

    def test_validation_precedes_network_and_protects_every_destination(self):
        with patch.object(fetch, "collect") as service:
            for opts in ({"cache": self.book, "live": True}, {"cache": self.row, "live": True},
                         {"cache": self.cache}, {"replay": self.cache, "live": True}):
                with self.assertRaises(ValueError):
                    cli.execute(self.plan, self.book, self.row, **opts)
            with self.assertRaises(ValueError):
                cli.execute(self.plan, self.book, self.plan, live=True)
            with self.assertRaises(ValueError):
                cli.execute(self.plan, self.book, self.row, replay=self.cache)
            service.assert_not_called()
        self.assertFalse(self.row.exists())

class MultipleViews(unittest.TestCase):
    def test_one_paper_reporting_replication_and_synthesis_keeps_both_scopes(self):
        sources = [{"id": key, "title": key, "doi": "10.1234/paper", "role": role,
                    "locator": "https://doi.org/10.1234/paper", "origins": origins,
                    "access": "excerpt", "supplied": True}
                   for key, role, origins in (("UM", "synthesis", ["U", "M"]), ("U", "primary", ["U"]))]
        data = {"question": "Review", "sources": sources}
        index_record = {"source": "MED", "id": "123", "doi": "10.1234/paper"}
        page = {"hitCount": 1, "resultList": {"result": [index_record]}}
        result = fetch.collect(request("europepmc"), live=True, fetch=Mock(return_value=mock_page(page)))
        log = ledger.integrate(data, result)
        row = log["searches"][0]
        self.assertEqual(row["found"], ["U"])
        self.assertEqual(row["retrieval"]["same_publication"], {"U": ["U", "UM"]})
        self.assertEqual(row["retrieval"]["conflicts"], [])
        self.assertEqual(log["sources"][0]["origins"], ["U", "M"])
        self.assertEqual(log["sources"][1]["role"], "primary")
        self.assertEqual(log["sources"][1]["europepmc"], "MED:123")

    def test_two_accessions_do_not_disappear_into_a_shared_doi(self):
        same = [{"id": "A", "doi": "10.1234/paper", "europepmc": "MED:1"},
                {"id": "B", "doi": "10.1234/paper", "europepmc": "MED:2"}]
        new, found, conflicts = ledger.merge_candidates(same, [{"doi": "10.1234/paper"}], "Q")
        self.assertEqual((new, found, conflicts), (same, [], [1]))

class PublishedComparisons(unittest.TestCase):
    def test_report_and_ledger_distinguish_the_text_from_the_figure_row(self):
        folder = SCRIPTS.parent / "assets/research"
        report = (folder / "notes-report.md").read_text(encoding="utf-8")
        book = cli.read_json(folder / "notes-ledger.json")
        locators = " ".join(e["location"] for c in book["claims"] for e in c["evidence"]
                            if e["source"] in ("U", "UM") and "location" in e)
        for text in (report, locators):
            self.assertIn("−0.45", text)
            self.assertIn("−0.46", text)
            self.assertIn("−0.15 to 0.84", text)
        self.assertIn("Figure 2", locators)

class IndexCoverageReview(unittest.TestCase):
    def setUp(self):
        book = {"question": "Review", "claims": [{"id": "A", "text": "Claim"}]}
        plan = request(page_size=1, targets=["A"], purpose="challenge")
        response = mock_page(cross_response([{"title": ["Unidentified"]}], 9))
        self.log = ledger.integrate(book, fetch.collect(plan, live=True, fetch=Mock(return_value=response)))

    def test_unresolved_identifiers_do_not_mean_zero_hits_or_no_opposing_studies(self):
        result = dybdesok.investigate(self.log)
        claim = result["claims"][0]
        self.assertEqual(result["rounds"][0]["empty"], [])
        self.assertEqual(claim["empty_challenges"], [])
        self.assertEqual(claim["limited_searches"], ["Q1"])
        self.assertIn("review_coverage", claim["actions"])
        stats = ledger.report(self.log)["search_trace"]["indexed_coverage"]["Q1"]
        self.assertEqual((stats["returned"], stats["leads"], stats["unmatched"]), (1, 0, 1))
        self.assertNotIn("Unidentified", str(stats))

    def test_inflated_coverage_or_claimed_completion_fails_existing_ledger_checks(self):
        row = self.log["searches"][0]
        saved = row["retrieval"]
        for fields in ({"unidentified": 0}, {"repeated": 1}, {"returned": 9},
                       {"stop": "reported_total"}, {"conflicts": [9]}, {"stop": "blocked"}):
            row["retrieval"] = {**saved, **fields}
            with self.subTest(fields=fields), self.assertRaises(ValueError):
                ledger.report(self.log)

class RecordedIndexTrial(unittest.TestCase):
    def test_replay_preserves_prior_findings_without_treating_new_leads_as_read(self):
        folder = SCRIPTS.parent / "assets/research"
        initial = folder / "notes-ledger.json"
        trial = folder / "index-trial.json"
        self.assertNotIn('"title"', trial.read_text(encoding="utf-8"))
        self.assertEqual(index.prepare(cli.read_json(folder / "index-request.json")),
                         cli.read_json(trial)[0]["result"]["request"])
        with TemporaryDirectory() as tmp, patch.object(fetch, "build_opener", side_effect=AssertionError("network")):
            output = Path(tmp) / "replay.json"
            result = cli.replay_series(trial, initial, output)
            self.assertEqual((result["runs"], result["returned"], result["added"]), (5, 18, 14))
            current = cli.read_json(output)
            old = cli.read_json(initial)
            self.assertEqual(current["claims"], old["claims"])
            review = dybdesok.investigate(current)
            self.assertEqual(review["rounds"][-1]["round"], 11)
            last = current["searches"][-1]
            self.assertEqual(last["retrieval"]["same_publication"], {"U": ["U", "UM"]})
            self.assertEqual(last["found"], ["U"])
            self.assertEqual(current["searches"][-4]["found"], ["M"])
            self.assertTrue(all(s["role"] == "lead" and s["access"] == "metadata"
                                for s in current["sources"][-14:]))
            with self.assertRaises(ValueError):
                cli.replay_series(trial, initial, output)

    def test_corruption_in_a_later_request_does_not_publish_a_partial_replay(self):
        folder = SCRIPTS.parent / "assets/research"
        entries = cli.read_json(folder / "index-trial.json")
        entries[-1]["result"]["date"] = "2000-01-01"
        with TemporaryDirectory() as tmp:
            corrupt, output = Path(tmp) / "bad.json", Path(tmp) / "out.json"
            cli.save(corrupt, entries)
            with self.assertRaises(ValueError):
                cli.replay_series(corrupt, folder / "notes-ledger.json", output)
            self.assertFalse(output.exists())
