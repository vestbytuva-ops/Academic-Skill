"""Check the installed style catalog and CSL metadata without a network or renderer."""

import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from xml.etree import ElementTree as ET

SKILL = Path(__file__).resolve().parents[1] / "skills/academic-skill"
with patch.object(sys, "path", [str(SKILL / "scripts"), *sys.path]):
    import referansestil as styles


class StyleCatalog(unittest.TestCase):
    def test_the_four_profiles_are_independent_and_have_attribution(self):
        self.assertEqual(set(styles.STYLES), {"apa7", "harvard", "ieee", "vancouver"})
        folder = SKILL / "assets/csl"
        credit = (folder / "ATTRIBUTION.md").read_text(encoding="utf-8")
        self.assertIn("https://citationstyles.org/", credit)
        for key, style in styles.STYLES.items():
            with self.subTest(key=key):
                result = styles.profile(key)
                self.assertEqual(result["family"], "numeric" if key in ("vancouver", "ieee") else "author-date")
                self.assertEqual(folder / result["file"], style.file)
                self.assertIn(result["file"], credit)
                info = ET.parse(style.file).getroot().find(styles.CSL + "info")
                self.assertTrue(info.findall(styles.CSL + "author"))
                self.assertIn("by-sa/3.0/", info.find(styles.CSL + "rights").get("license"))

    def test_no_fallback_for_unrecognized_or_mismatched_styles(self):
        for invalid in ("APA", "other.csl", "../ieee", "https://example.org"):
            with self.assertRaises(ValueError):
                styles.profile(invalid)
        wrong = styles.STYLES["harvard"].file
        with TemporaryDirectory() as folder, patch.object(styles, "DIRECTORY", Path(folder)):
            path = Path(folder) / "ieee.csl"
            for data in (b"<", b"<style/>", wrong.read_bytes()):
                path.write_bytes(data)
                with self.assertRaises(ValueError):
                    styles.profile("ieee")


def example(key="book"):
    return {
        "id": key, "type": "book", "title": "An example", "issued": {"date-parts": [[2022]]},
        "author": [{"family": "Example", "given": "Anne"}],
        "publisher": "Example Press", "publisher-place": "Oslo",
    }


class FieldChecks(unittest.TestCase):
    def test_style_review_is_opt_in_and_avoids_reprinting_personal_data(self):
        items = [{"id": "A", "note": "Private note"}]
        self.assertEqual(styles.references.audit(items)["review"], [])
        out = styles.inspect(items, "apa7")
        self.assertEqual(out["style"]["key"], "apa7")
        self.assertEqual(out["style_checks"][0]["issues"], [
            "check_type", "check_title", "check_authorship", "check_publication_date",
        ])
        self.assertNotIn("Private note", str(out))

    def test_organizations_edited_books_and_incomplete_names(self):
        for entry in (example(), dict(example(), author=[], editor=[{"family": "Writer"}]),
                      dict(example(), author=[{"literal": "Reading Council"}])):
            self.assertEqual(styles.inspect([entry], "harvard")["review"], [])
        wrong = dict(example(), author=[{"family": "Example"}, {"given": "Anne"}],
                     editor=[{"literal": "Group", "family": "Name"}], issued={"raw": "forthcoming"})
        out = styles.inspect([wrong], "apa7")
        self.assertEqual(out["style_checks"][0]["issues"],
                         ["check_author_2", "check_editor_1", "check_publication_date"])
        self.assertNotIn("Group", str(out))
        with self.assertRaises(ValueError):
            styles.inspect([dict(example(), author="Private")], "apa7")

    def test_journal_article_identifiers_and_verified_abbreviations(self):
        entry = dict(example(), type="article-journal", volume=2, number="e29")
        entry["container-title"] = "Journal of Examples"
        self.assertEqual(styles.publication_fields(entry, "apa7"), [])
        self.assertEqual(styles.publication_fields(entry, "vancouver"), ["check_journal_abbreviation"])
        entry["container-title-short"] = "J Examples"
        self.assertEqual(styles.publication_fields(entry, "ieee"), [])
        del entry["number"], entry["volume"]
        self.assertEqual(styles.publication_fields(entry, "harvard"),
                         ["check_pages_or_article_number", "check_volume_or_early_release"])

    def test_chapters_reports_and_webpages_get_specific_checks(self):
        self.assertEqual(styles.publication_fields(dict(example(), type="chapter"), "apa7"),
                         ["check_container_title", "check_pages_or_article_number", "check_book_editors"])
        self.assertEqual(styles.publication_fields({"type": "report"}, "apa7"),
                         ["check_publisher_or_institution"])
        page = {"type": "webpage", "URL": "https://example.org"}
        self.assertEqual(styles.publication_fields(page, "harvard"), ["check_access_date"])
        self.assertFalse(styles.publication_fields(page, "apa7"))
        self.assertEqual(styles.publication_fields({"type": "map"}, "ieee"), ["manual_source_type"])
        self.assertIn("check_publisher_place", styles.publication_fields({"type": "book"}, "ieee"))


def group(*ids):
    return {"t": "Cite", "c": [[{"citationId": key} for key in ids], []]}


def document(*groups):
    return {"pandoc-api-version": [1, 23], "meta": {}, "blocks": [{"t": "Para", "c": list(groups)}]}


class CitationOrder(unittest.TestCase):
    def test_nested_groups_reuse_numbers_and_nocite_does_not_consume_them(self):
        items = [example(i) for i in ("A", "B", "C", "D")]
        doc = document(group("B", "A"), {"t": "Note", "c": [group("A", "C", "B")]})
        doc["meta"] = {"nocite": group("D"), "abstract": group("C")}
        for style in ("ieee", "vancouver"):
            result = styles.inspect(items, style, doc)
            self.assertEqual(result["review"], [])
            self.assertEqual(result["sequence"], {
                "basis": "document", "first_use": ["C", "B", "A"],
                "groups": [
                    {"location": "meta.abstract", "ids": ["C"], "numbers": [1]},
                    {"location": "block 1", "ids": ["B", "A"], "numbers": [2, 3]},
                    {"location": "block 1", "ids": ["A", "C", "B"], "numbers": [3, 1, 2]},
                ],
            })

    def test_author_date_and_no_document_never_imply_an_observed_numeric_order(self):
        items = [example(3), example("A")]
        result = styles.inspect(items, "apa7")
        self.assertEqual(result["sequence"]["basis"], "example_list_order")
        self.assertEqual(result["sequence"]["first_use"], ["3", "A"])
        self.assertNotIn("numbers", result["sequence"]["groups"][0])
        result = styles.inspect(items, "vancouver", document(group("A", "miss")))
        self.assertEqual(result["missing"], {"miss": ["block 1"]})
        self.assertEqual(result["unused"], ["3"])
        self.assertEqual(result["sequence"]["basis"], "unresolved")
        self.assertNotIn("numbers", result["sequence"]["groups"][0])

    def test_same_year_and_shortened_names_are_candidates_not_invented_suffixes(self):
        def author(name):
            return {"family": name}

        items = [dict(example(i), author=[author("First"), author("Second"), author(last)])
                 for i, last in enumerate(("Third", "Fourth", "Third"), 1)]
        items.append(dict(example("D"), author=items[0]["author"], issued={"date-parts": [[2021]]}))
        self.assertEqual(styles.inspect(items, "apa7")["similar_citations"], [[1, 2, 3]])
        self.assertEqual(styles.inspect(items, "harvard")["similar_citations"], [[1, 3]])
        self.assertEqual(styles.inspect(items, "ieee")["similar_citations"], [])
        self.assertNotIn("year-suffix", str(items))

    def test_numeric_preview_cannot_assign_a_single_number_to_duplicate_keys(self):
        result = styles.inspect([example(1), example("1")], "ieee")
        self.assertEqual(result["sequence"]["basis"], "unresolved")
        self.assertNotIn("numbers", result["sequence"]["groups"][0])
