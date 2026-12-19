"""Guard against accidental changes to the numerical evidence in a statement."""

import sys
import unittest
from pathlib import Path
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/academic-skill/scripts"
with patch.object(sys, "path", [str(SCRIPTS), *sys.path]):
    from tallbelegg import compare


class NumericalEvidence(unittest.TestCase):
    def test_small_ratios_across_languages_preserve_both_counts(self):
        nb = ["null", "en", "to", "tre", "fire", "fem", "seks", "sju", "åtte", "ni", "ti",
              "elleve", "tolv", "tretten", "fjorten", "femten", "seksten", "sytten", "atten", "nitten", "tjue"]
        nn = [nb[0], "ein", *nb[2:]]
        en = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten",
              "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen",
              "eighteen", "nineteen", "twenty"]
        for total in range(1, 21):
            for count in range(total + 1):
                sources = [f"{nb[count]} av de {nb[total]}", f"{nn[count]} av dei {nn[total]}",
                           f"{en[count]} out of the {en[total]}", f"{count} of {total}", f"{count}/{total}"]
                pairs = [(count, total), ((count + 1) % 21, total), (count, total + 1), (total, count)]
                for source in sources:
                    for a, b in pairs:
                        claim = f"{a} av {b}"
                        expected = [] if (a, b) == (count, total) else [1]
                        self.assertEqual(compare(claim, [source]), {"checked": 1, "unmatched": expected},
                                         (claim, source))

    def test_claim_cannot_promote_nine_of_fourteen_to_everyone(self):
        excerpt = ["9 av 14 studenter brukte ordlisten."]
        for claim in ["9 av 14", "9 of 14.", "9 out of 14", "9/14"]:
            with self.subTest(claim=claim):
                self.assertEqual(compare(claim, excerpt), {"checked": 1, "unmatched": []})
        for claim in ["14 av 14", "9 av 15", "14/9", "18 av 28"]:
            with self.subTest(claim=claim):
                self.assertEqual(compare(claim, excerpt)["unmatched"], [1])

    def test_no_recombination_of_counts_from_unrelated_quotes(self):
        self.assertEqual(compare("9 av 14", ["9 av 10", "2 av 14"])["unmatched"], [1])
        self.assertEqual(compare("9 av 14", ["9", "14"])["unmatched"], [1])
        self.assertEqual(compare("9 av 14 og 5 av 8", ["9 av 14.", "5/8."])["unmatched"], [])

    def test_reuse_and_omission_are_distinct(self):
        self.assertEqual(compare("12, 6, 12.", ["12, 6, 7."])["unmatched"], [3])
        self.assertEqual(compare("Just 6", ["12, 6, 7."])["unmatched"], [])
        self.assertEqual(compare("None", ["All 12"])["checked"], 0)

    def test_no_binary_float_rounding_or_lost_sign(self):
        self.assertEqual(compare("−0,35", ["-0.350"])["unmatched"], [])
        self.assertEqual(compare("0.35", ["−0,35"])["unmatched"], [1])
        self.assertEqual(compare("9007199254740993", ["9007199254740992"])["unmatched"], [1])

    def test_units_percentage_points_and_comparison_operators(self):
        for left, right in [("5 prosent", "5%"), ("5,0 prosentpoeng", "5 percentage points"),
                            ("5 mg", "5mg"), ("2 poeng", "2 points"), ("p≤0,05", "p <= .05")]:
            with self.subTest(claim=left):
                self.assertEqual(compare(left, [right]), {"checked": 1, "unmatched": []})
        for left, right in [("5%", "5 poeng"), ("5%", "5 prosentpoeng"), ("5", "5%"),
                            ("5 g", "5 mg"), ("5 m", "5 km"), ("p < 0.05", "p > 0.05"),
                            ("5 mg", "5"), ("2 av 4", "2%"), ("2.5", "2.5 kg")]:
            with self.subTest(claim=left):
                self.assertEqual(compare(left, [right])["unmatched"], [1])

    def test_number_words_only_in_explicit_ratios(self):
        quotes = ["Åtte av de opprinnelige 14 svarte.", "Fem av de åtte brukte ordlisten."]
        for claim in ("8 av 14 og 5/8", "Eight of the original fourteen and five out of eight.",
                      "Åtte av dei same 14 og fem av dei åtte."):
            self.assertEqual(compare(claim, quotes), {"checked": 2, "unmatched": []})
        self.assertEqual(compare("Six of eight.", quotes)["unmatched"], [1])
        self.assertEqual(compare("En tekst og ein tabell.", quotes)["checked"], 0)
        self.assertEqual(compare("2,5 av 10", ["5/10"])["unmatched"], [1])

    def test_ambiguous_grouping_or_missed_digits_are_not_silent(self):
        for phrase in ("1,200", "1.200,50", "1 200", "1\u202f200", "1e-5", "3×10⁻²", "12km2"):
            with self.subTest(text=phrase):
                self.assertTrue(compare(phrase, [phrase]).get("check_format"))
        self.assertTrue(compare("1.2", ["1,200"]).get("check_format"))
        self.assertFalse(compare("0,125", [".125"]).get("check_format"))

    def test_reversed_time_points_and_spaced_signs_need_inspection(self):
        result = compare("Before 5 and after 8", ["Before 8 and after 5"])
        self.assertTrue(result["check_order"])
        self.assertFalse(result["unmatched"])
        self.assertNotIn("check_order", compare("5 and 8", ["5 and 8"]))
        self.assertTrue(compare("5%", ["− 5%"])["check_format"])
        self.assertEqual(compare("4 pp", ["4 prosentpoeng"])["unmatched"], [])

    def test_changed_divisor_and_per_mille_are_not_lost(self):
        for left, right in (("5 mg / kg", "5 mg/kg"), ("2 μg/ml", "2 µg/mL"),
                            ("5 per cent", "5%"), ("1 promille", "1 ‰"), ("1 per mille", "1‰")):
            with self.subTest(left=left, right=right):
                self.assertEqual(compare(left, [right]), {"checked": 1, "unmatched": []})
        for left, right in (("5 mg", "5 mg/kg"), ("5 mg/dL", "5 mg/mL"), ("7 m/s", "7 m"),
                            ("1 ‰", "1%"), ("1", "1 promille")):
            with self.subTest(left=left, right=right):
                self.assertEqual(compare(left, [right])["unmatched"], [1])

    def test_unparsed_ranges_and_combinations_require_review(self):
        for phrase in ("9–14", "9 - 14", "1:3", "±5", "≈ 0,5", "5 mg/day", "9 km per time", "5 × 9"):
            with self.subTest(text=phrase):
                self.assertTrue(compare(phrase, [phrase]).get("check_format"))

    def test_order_check_allows_extra_context_and_repeated_values(self):
        quote = ["In 2020 we observed 14 and in 2021 we observed 9."]
        self.assertTrue(compare("From 9 to 14", quote)["check_order"])
        self.assertNotIn("check_order", compare("From 14 to 9", quote))
        self.assertNotIn("check_order", compare("From 9 to 14", ["14, 9, 14."]))
        self.assertTrue(compare("9, 9, 14", ["9, 14, 9, 8."])["check_order"])
