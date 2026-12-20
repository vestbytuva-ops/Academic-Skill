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
