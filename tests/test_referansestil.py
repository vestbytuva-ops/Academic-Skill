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
