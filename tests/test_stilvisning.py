"""Test citation preparation and local Pandoc output on fictional examples."""

import json
import shutil
import subprocess
import sys
import unittest
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

SKILL = Path(__file__).resolve().parents[1] / "skills/academic-skill"
with patch.object(sys, "path", [str(SKILL / "scripts"), *sys.path]):
    import referansestil as styles
    import stildata as data
    import stilvisning as preview


class RenderData(unittest.TestCase):
    def test_valid_dates_keep_their_precision_and_invalid_dates_are_not_silently_formatted(self):
        for parts in ([[2024]], [[2024, 2]], [[2024, 2, 29]], [[2023], [2024, 2]]):
            self.assertEqual(data.date_parts({"date-parts": parts}), parts)
        for parts in ([[True]], [["April"]], [[2023, 2, 29]], [[2025, 13]], [[2025], [2023]], [[]]):
            item = {"id": "x", "issued": {"date-parts": parts}, "accessed": {"date-parts": parts}}
            with self.subTest(parts=parts):
                self.assertNotIn("issued", data.bibliographic_item(item, "x"))
                issues = styles.check_common(item)
                self.assertIn("check_publication_date", issues)
                self.assertIn("check_access_date", issues)

    def test_omitted_links_cannot_disappear_from_the_preview_without_an_issue(self):
        item = {"id": "x", "URL": "https://example.org:99999", "DOI": "10.0000/id?private"}
        report = styles.inspect([item], "ieee")
        self.assertIn("doi_omitted_from_preview", report["style_checks"][0]["issues"])
        self.assertIn("url_omitted_from_preview", report["style_checks"][0]["issues"])
        self.assertNotIn("private", str(report))
        self.assertNotIn("99999", str(report))

    def test_only_explicit_metadata_survives_and_the_original_is_untouched(self):
        entry = {
            "id": "private", "type": "article-journal", "title": "Reading", "abstract": "private",
            "note": "private", "file": "/private", "article-number": "e14",
            "author": [{"family": "Berg", "given": "Anne", "address": "private"}],
            "issued": {"date-parts": [[2021]], "note": "private"},
            "DOI": "https://doi.org/10.0000/A%28B%29?user=private#fragment",
            "URL": "https://example.org/paper?utm_source=chatgpt.com&edition=2#page=3",
        }
        before = deepcopy(entry)
        cleaned = data.bibliographic_item(entry, "item1")
        self.assertEqual(cleaned["DOI"], "10.0000/A(B)")
        self.assertEqual(cleaned["URL"], "https://example.org/paper?edition=2#page=3")
        self.assertEqual(cleaned["number"], "e14")
        self.assertNotIn("private", json.dumps(cleaned))
        self.assertEqual(before, entry)

    def test_no_file_links_or_ambiguous_doi_paths(self):
        for value in ("file:///private", "https://name:password@example.org", "bad", "http://[", " https://x"):
            self.assertIsNone(data.web_link(value))
        for value in ("bad", "10.0000/x?private", "10.0000/a#b", "10.0000/../x", 12):
            self.assertIsNone(data.bare_doi(value))
        self.assertEqual(data.bare_doi("doi: 10.0000/Test"), "10.0000/Test")
        with self.assertRaises(ValueError):
            data.bibliographic_item({"translator": ["A"]}, "item")


def citation(key, **fields):
    return {"t": "Cite", "c": [[dict(citationId=key, **fields)], []]}


def manuscript(*nodes):
    return {"pandoc-api-version": [1, 22], "meta": {}, "blocks": [{"t": "Para", "c": list(nodes)}]}


class CitationDocument(unittest.TestCase):
    def setUp(self):
        self.items = [{"id": "A", "title": "Unused"}, {"id": "B", "title": "Used"}]

    def test_only_citations_and_selected_entries_are_sent_to_the_formatter(self):
        cite = citation("B", citationSuffix=[{"t": "Str", "c": "p. 17"}], citationMode={"t": "AuthorInText"})
        doc = manuscript({"t": "Str", "c": "Private text"}, cite)
        doc["meta"].update({"bibliography": "private.json", "csl": "https://example.org/other.csl"})
        report = styles.inspect(self.items, "apa7", doc)
        trial, records, reverse = data.prepare(self.items, doc, report, "nb-NO")
        self.assertEqual(records, [{"title": "Used", "id": "item2"}])
        self.assertEqual(reverse, {"item2": "B"})
        self.assertEqual(set(trial["meta"]), {"lang"})
        self.assertNotIn("private", json.dumps(trial).lower())
        self.assertIn("p. 17", json.dumps(trial))
        self.assertIn("AuthorInText", json.dumps(trial))

    def test_nocite_and_wildcard_add_bibliography_entries_without_fake_citations(self):
        for value in ("*", "A"):
            doc = manuscript(citation("B"))
            doc["meta"]["nocite"] = citation(value)
            report = styles.inspect(self.items, "ieee", doc)
            trial, records, _ = data.prepare(self.items, doc, report, "en-US")
            self.assertEqual(len(records), 2)
            self.assertEqual(len(trial["blocks"]), 1)
            self.assertIn("item1", str(trial["meta"]["nocite"]))

    def test_invalid_or_unresolved_documents_are_not_rendered(self):
        for doc in (manuscript(citation("B", citationSuffix=[{"t": "RawInline", "c": ["html", "private"]}])),
                    manuscript(citation("C")), manuscript(), manuscript(citation("A", citationMode={}))):
            report = styles.inspect(self.items, "ieee", doc)
            with self.assertRaises(ValueError):
                data.prepare(self.items, doc, report, "en-US")


class Formatter(unittest.TestCase):
    def setUp(self):
        self.items = json.loads((SKILL / "assets/doi/kilder.json").read_text(encoding="utf-8"))

    def test_unresolved_keys_keep_the_original_review_without_launching_pandoc(self):
        doc = manuscript(citation("Missing"))
        report = styles.inspect(self.items, "ieee", doc)
        with patch.object(preview, "render") as run:
            self.assertIsNone(preview.add_preview(self.items, doc, report, "nb"))
            run.assert_not_called()
        self.assertNotIn("preview", report)
        self.assertEqual(report["missing"], {"Missing": ["block 1"]})

    @unittest.skipUnless(shutil.which("pandoc"), "Pandoc is optional")
    def test_report_retains_page_locators_or_marks_the_need_for_review(self):
        suffix = [{"t": "Str", "c": ","}, {"t": "Space"}, {"t": "Str", "c": "s. 7"}]
        doc = manuscript(citation("B", citationSuffix=suffix))
        for key in ("apa7", "ieee", "harvard", "vancouver"):
            report = styles.inspect(self.items, key, doc)
            preview.add_preview(self.items, doc, report, "nb")
            self.assertEqual(report["preview"]["locale"], "nb-NO")
            if key == "vancouver":
                self.assertIn("check locator", report["review"][-1])
            else:
                self.assertIn("7", report["preview"]["citations"][0]["text"])

    def test_cli_requires_an_explicit_profile_for_rendering(self):
        cmd = [sys.executable, "-S", str(SKILL / "scripts/sjekk_referanser.py"),
               str(SKILL / "assets/doi/kilder.json")]
        for flags in (["--preview"], ["--language", "en"], ["--style", "unknown"]):
            result = subprocess.run(cmd + flags, capture_output=True)
            self.assertEqual(result.returncode, 2)
            self.assertFalse(result.stdout)
        result = subprocess.run(cmd + ["--style", "apa7"], capture_output=True)
        self.assertEqual(result.returncode, 1)
        self.assertNotIn("preview", json.loads(result.stdout))

    def test_missing_pandoc_does_not_disable_the_local_checks(self):
        with patch.object(preview.shutil, "which", return_value=None):
            report = styles.inspect(self.items, "apa7")
            with self.assertRaisesRegex(ValueError, "Pandoc"):
                preview.render(self.items, None, report, "nb-NO")

    def test_vancouver_name_compatibility_retains_attribution_and_source_bytes(self):
        style = styles.STYLES["vancouver"]
        original = style.file.read_bytes()
        with TemporaryDirectory() as root:
            copy = Path(root) / "test.csl"
            preview.stage_style(style, copy)
            staged = copy.read_text(encoding="utf-8")
            self.assertEqual(staged.count("explicit CSL default"), 3)
            self.assertEqual(staged.split("</info>")[0], original.decode().split("</info>")[0])
        self.assertEqual(style.file.read_bytes(), original)

    @unittest.skipUnless(shutil.which("pandoc"), "Pandoc is optional")
    def test_vancouver_uses_surname_then_initials_with_both_citeproc_generations(self):
        self.items[0]["author"] = [{"family": "Example", "given": "Anne Mari"}]
        report = styles.inspect(self.items, "vancouver")
        result, _ = preview.render(self.items, None, report, "en-US")
        entry = result["blocks"][-1]["c"][1][0]
        self.assertRegex(json.dumps(entry), r'"Example".*"AM\.?"')
        self.assertNotIn("Anne", json.dumps(entry))

    def test_formatter_errors_are_bounded_and_do_not_reprint_sensitive_diagnostics(self):
        with patch.object(preview.subprocess, "run") as run:
            run.return_value = subprocess.CompletedProcess([], 1, b"", b"private")
            with self.assertRaises(ValueError) as error:
                preview.pandoc("pandoc", ".", [], b"")
            self.assertNotIn("private", str(error.exception))
            self.assertIn("--sandbox", run.call_args.args[0])
            self.assertNotIn("shell", run.call_args.kwargs)
            self.assertEqual(run.call_args.kwargs["timeout"], preview.TIMEOUT)
            run.side_effect = subprocess.TimeoutExpired("pandoc", preview.TIMEOUT)
            with self.assertRaisesRegex(ValueError, "too long"):
                preview.pandoc("pandoc", ".", [], b"")
        for malformed in (b"{}", b"[]", b"not json"):
            with self.assertRaises(ValueError):
                preview.as_document(malformed)

    @unittest.skipUnless(shutil.which("pandoc"), "Pandoc is optional")
    def test_real_citeproc_processes_only_the_synthetic_local_document(self):
        doc = manuscript(citation("B"), citation("A"), citation("B"))
        doc["meta"]["csl"] = "private"
        original = deepcopy(doc)
        for style in styles.STYLES:
            with self.subTest(style=style):
                report = styles.inspect(self.items, style, doc)
                output, reverse = preview.render(self.items, doc, report, "en-US")
                self.assertEqual(reverse, {"item1": "A", "item2": "B"})
                self.assertEqual(len(output["blocks"]), 4)
                self.assertEqual(output["blocks"][-1]["c"][0][0], "refs")
                self.assertEqual(len(output["blocks"][-1]["c"][1]), 2)
                self.assertNotIn("https://doi.org/https://", json.dumps(output))
                self.assertNotIn("private", json.dumps(output))
        self.assertEqual(doc, original)

    def test_visible_text_does_not_copy_link_destinations_or_raw_commands(self):
        label = [{"t": "Str", "c": "Source"}]
        link = {"t": "Link", "c": [["", [], []], label, ["private", ""]]}
        self.assertEqual(preview.visible([link]), "Source")
        with self.assertRaises(ValueError):
            preview.visible([{"t": "RawInline", "c": ["html", "private"]}])

    @unittest.skipUnless(shutil.which("pandoc"), "Pandoc is optional")
    def test_rendered_order_is_preserved_and_failed_coverage_is_not_published(self):
        doc = manuscript(citation("B"), citation("A"), citation("B"))
        for style, expected in (("ieee", ["[1]", "[2]", "[1]"]), ("vancouver", ["(1)", "(2)", "(1)"])):
            report = styles.inspect(self.items, style, doc)
            output, reverse = preview.render(self.items, doc, report, "en-US")
            rendered = preview.summarize(output, reverse, report)
            self.assertEqual([c["text"] for c in rendered["citations"]], expected)
            self.assertEqual([r["id"] for r in rendered["bibliography"]], ["B", "A"])
            rows = output["blocks"][-1]["c"][1]
            rows[1] = deepcopy(rows[0])
            with self.assertRaisesRegex(ValueError, "key"):
                preview.summarize(output, reverse, report)
            rows.pop()
            with self.assertRaisesRegex(ValueError, "Incomplete"):
                preview.summarize(output, reverse, report)
            output["blocks"].pop()
            with self.assertRaises(ValueError):
                preview.summarize(output, reverse, report)


@unittest.skipUnless(shutil.which("pandoc"), "Pandoc is optional")
class WorkedExample(unittest.TestCase):
    def test_actual_source_order_year_suffixes_and_numeric_reuse(self):
        with TemporaryDirectory() as folder:
            sample = SKILL / "assets/referansestil"
            doc = Path(folder) / "manus.json"
            subprocess.run(["pandoc", "--sandbox", "-f", "markdown", "-t", "json", str(sample / "manus.md"),
                            "-o", str(doc)], cwd=folder, check=True)
            for style, expected in {
                "apa7": ["(Solheim & Li, 2025)", "(Berg, 2024b)", "(Berg, 2024a)", "(Solheim & Li, 2025)"],
                "harvard": ["(Solheim and Li, 2025)", "(Berg, 2024b)", "(Berg, 2024a)", "(Solheim and Li, 2025)"],
                "ieee": ["[1]", "[2]", "[3]", "[1]"],
                "vancouver": ["(1)", "(2)", "(3)", "(1)"],
            }.items():
                with self.subTest(style=style):
                    cmd = [sys.executable, "-S", "-X", "utf8", str(SKILL / "scripts/sjekk_referanser.py"),
                           str(sample / "kilder.json"), "--document", str(doc), "--style", style,
                           "--preview", "--language", "en"]
                    output = json.loads(subprocess.check_output(cmd, cwd=folder))
                    self.assertEqual(output["review"], [])
                    rows = output["preview"]
                    self.assertEqual([entry["text"] for entry in rows["citations"]], expected)
                    order = [entry["id"] for entry in rows["bibliography"]]
                    if style in ("apa7", "harvard"):
                        self.assertEqual(order, ["design", "using", "follow"])
                        self.assertIn("2024a", rows["bibliography"][0]["text"])
                    else:
                        self.assertEqual(order, ["follow", "using", "design"])
                    self.assertNotIn("https://doi.org/https://", json.dumps(rows))

class MarkdownInput(unittest.TestCase):
    def test_markdown_requires_pandoc_and_unambiguous_text_input(self):
        sample = SKILL / "assets/referansestil"
        with patch.object(preview.shutil, "which", return_value=None), self.assertRaisesRegex(ValueError, "Pandoc"):
            preview.read_markdown(sample / "manus.md")
        with TemporaryDirectory() as root:
            path = Path(root) / "work.md"
            path.write_bytes(b"\0")
            with self.assertRaisesRegex(ValueError, "null"):
                preview.read_markdown(path)
            result = subprocess.run(
                [sys.executable, "-S", str(SKILL / "scripts/sjekk_referanser.py"), str(sample / "kilder.json"),
                 "--markdown", str(path), "--document", str(path)], cwd=root, capture_output=True)
            self.assertEqual(result.returncode, 2)
            self.assertIn(b"not allowed with argument", result.stderr)

    @unittest.skipUnless(shutil.which("pandoc"), "Pandoc is optional")
    def test_parser_separates_code_comments_metadata_and_real_groups(self):
        source = """---
bibliography: private.json
csl: private.csl
nocite: '@design'
---

<!-- [@hidden] -->
`[@command]` user@example.org

Private text [@follow, p. 14; @using].

~~~
[@code]
~~~

Again [@follow].
"""
        with TemporaryDirectory() as root:
            path = Path(root) / "my notes.md"
            path.write_text(source, encoding="utf-8-sig")
            doc = preview.read_markdown(path)
            items = json.loads((SKILL / "assets/referansestil/kilder.json").read_text(encoding="utf-8"))
            report = styles.inspect(items, "apa7", doc)
            self.assertEqual(report["review"], [])
            self.assertEqual(report["nocite"], ["design"])
            self.assertEqual(report["sequence"]["first_use"], ["follow", "using"])
            self.assertEqual([g["ids"] for g in report["sequence"]["groups"]], [["follow", "using"], ["follow"]])
            preview.add_preview(items, doc, report, "en")
            self.assertEqual(len(report["preview"]["bibliography"]), 3)
            self.assertIn("14", report["preview"]["citations"][0]["text"])
            self.assertNotIn("private", json.dumps(report).lower())
            self.assertEqual(path.read_text(encoding="utf-8-sig"), source)
            self.assertEqual(list(Path(root).iterdir()), [path])
