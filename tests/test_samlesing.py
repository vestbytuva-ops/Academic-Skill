"""Check paired reviews and the limits of the initial agreement estimate."""

import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

SKILL = Path(__file__).resolve().parents[1] / "skills/academic-skill"
with patch.object(sys, "path", [str(SKILL / "scripts"), *sys.path]):
    import samlesing as reviews
    from vurderingsskjema import Vote

YES = Vote("include")
NO = Vote("exclude", "Private reason")
MAYBE = Vote("uncertain", "Need method")


def compare(pairs):
    assigned = {str(i): None for i in range(len(pairs))}
    first = {str(i): a for i, (a, _) in enumerate(pairs) if a}
    second = {str(i): b for i, (_, b) in enumerate(pairs) if b}
    return reviews.compare(assigned, first, second)


class ReviewPairs(unittest.TestCase):
    def test_separate_missing_uncertain_disagreements_and_different_reasons(self):
        pairs = [(YES, YES), (YES, NO), (NO, Vote("exclude", "Other")), (MAYBE, MAYBE),
                 (None, YES), (YES, None), (None, None)]
        report = compare(pairs)
        self.assertEqual(report["assigned"], 7)
        self.assertEqual(report["pairs"], dict.fromkeys(reviews.STATES, 1))
        self.assertEqual([r["id"] for r in report["review"]], list("123456"))
        self.assertEqual(report["review"][1]["fields"], ["reason"])
        self.assertNotIn("Private", str(report))
        self.assertNotIn("Need method", str(report))

    def test_study_order_is_irrelevant_but_location_or_membership_needs_review(self):
        left = Vote("include", location="Table 1", studies=("X", "Y"))
        right = Vote("include", location="Table 1", studies=("Y", "X"))
        other = Vote("include", location="Table 2", studies=("X",))
        self.assertEqual(reviews.pair_state(left, right), ("agree", []))
        self.assertEqual(reviews.pair_state(left, other), ("different_details", ["location", "study_ids"]))

    def test_same_input_file_and_unknown_records_are_rejected(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "reader.csv"
            path.touch()
            with self.assertRaisesRegex(ValueError, "separate"):
                reviews.read_pair({}, [path, path])
        with self.assertRaises(ValueError):
            reviews.compare({"A": None}, {"B": NO}, {})

class InitialAgreement(unittest.TestCase):
    def test_known_two_by_two_table_reports_denominators_before_adjudication(self):
        pairs = [(YES, YES)] * 4 + [(YES, NO)] + [(NO, YES)] * 2 + [(NO, NO)] * 3
        result = compare(pairs + [(MAYBE, MAYBE), (None, YES), (NO, MAYBE)])
        metric = result["initial_agreement"]
        self.assertEqual((result["assigned"], metric["n"], metric["same"]), (13, 10, 7))
        self.assertEqual(metric["table"]["include"], {"include": 4, "exclude": 1})
        self.assertEqual(metric["table"]["exclude"], {"include": 2, "exclude": 3})
        self.assertAlmostEqual(metric["observed"], 0.7)
        self.assertAlmostEqual(metric["expected"], 0.5)
        self.assertAlmostEqual(metric["kappa"], 0.4)

    def test_missing_pairs_and_constant_categories_do_not_imply_perfect_kappa(self):
        none = reviews.agreement([(None, NO), (MAYBE, YES)])
        self.assertEqual(none["unavailable"], "no_paired_binary_decisions")
        self.assertIsNone(none["observed"])
        self.assertIsNone(none["kappa"])
        same = reviews.agreement([(YES, YES)] * 5)
        self.assertEqual(same["unavailable"], "no_variation")
        self.assertIsNone(same["kappa"])
        self.assertEqual(same["observed"], 1)

    def test_binary_agreement_is_distinct_from_matching_reasons(self):
        report = compare([(NO, Vote("exclude", "Different")), (YES, YES)])
        self.assertEqual(report["pairs"]["agree"], 1)
        self.assertEqual(report["initial_agreement"]["kappa"], 1)
        self.assertEqual(reviews.agreement([(YES, NO), (NO, YES)])["kappa"], -1)

    def test_counts_only_text_distinguishes_missing_uncertain_and_undefined_kappa(self):
        absent = compare([(YES, MAYBE), (None, YES)])
        constant = compare([(NO, NO), (NO, NO)])
        mixed = compare([(YES, YES), (NO, NO), (YES, NO), (MAYBE, NO), (None, None)])
        for language in ("nb", "nn", "en"):
            explanation = reviews.summary(absent, "screen", language)
            self.assertNotIn("0/0", explanation)
            self.assertIn(reviews.LABELS[language]["no_paired_binary_decisions"], explanation)
            self.assertIn(reviews.LABELS[language]["no_variation"], reviews.summary(constant, "screen", language))
            result = reviews.summary(mixed, "full_text", language)
            self.assertIn("2/3", result)
            self.assertIn("0.400" if language == "en" else "0,400", result)
            self.assertNotIn("Private", result)
            self.assertNotIn("method", result)
