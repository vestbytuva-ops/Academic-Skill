import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

SKILL = Path(__file__).resolve().parents[1] / "skills/academic-skill"
sys.path.insert(0, str(SKILL / "scripts"))
import lag_rapport
from report_labels import labels_for


class ReportCommandTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((SKILL / "assets/rapport-eksempel.json").read_text(encoding="utf-8"))

    def test_language_validation_preserves_legacy_default_and_supplied_fields(self):
        del self.data["language"]
        self.assertEqual(lag_rapport.validate(self.data)["language"], "nb")
        for code, tag in (("nb", "nb-NO"), ("nn", "nn-NO"), ("en", "en-US"), ("en-GB", "en-GB"),
                          ("fr", "fr-FR"), ("de", "de-DE"), ("es", "es-ES"), ("pt-BR", "pt-BR")):
            with self.subTest(language=code):
                report = {**self.data, "language": code}
                self.assertEqual(lag_rapport.validate(report), report)
                self.assertEqual(labels_for(code).tag, tag)
                self.assertEqual(labels_for(tag), labels_for(code))
        for invalid in ("", "unknown", None, ["en"], False):
            with self.subTest(language=invalid), self.assertRaisesRegex(ValueError, "language"):
                lag_rapport.validate({**self.data, "language": invalid})

    def test_rejects_invalid_or_unrepresentable_observations(self):
        for value in (None, True, "0", float("nan"), float("inf"), 12345678901234567):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "Row 1"):
                lag_rapport.validate({**self.data, "rows": [["First", value, 0]]})
        for rows in ([], [["Missing value", 1]], [[None, 1, 2]]):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                lag_rapport.validate({**self.data, "rows": rows})

    def test_failed_export_preserves_destination_and_removes_partial_files(self):
        source = SKILL / "assets/rapport-eksempel.json"
        with tempfile.TemporaryDirectory() as directory:
            single = Path(directory) / "existing.pdf"
            single.write_bytes(b"old PDF")
            bundle = Path(directory) / "new-bundle"

            def fail_on_pdf(path, data):
                path.write_bytes(b"partial result")
                if path.suffix == ".pdf":
                    raise ValueError("export error")

            with patch.object(lag_rapport, "write_format", side_effect=fail_on_pdf):
                for target, overwrite in ((single, True), (bundle, False)):
                    with self.assertRaisesRegex(ValueError, "export error"):
                        lag_rapport.generate(source, target, overwrite=overwrite)
            self.assertEqual(single.read_bytes(), b"old PDF")
            self.assertEqual(list(Path(directory).iterdir()), [single])

    def test_existing_file_requires_explicit_overwrite(self):
        source = SKILL / "assets/rapport-eksempel.json"

        def write_report(path, data):
            path.write_bytes(b"new PDF")

        with tempfile.TemporaryDirectory() as directory:
            destination = Path(directory) / "existing.pdf"
            destination.write_bytes(b"old PDF")
            with patch.object(lag_rapport, "write_format", side_effect=write_report) as write:
                with self.assertRaisesRegex(FileExistsError, "--overwrite"):
                    lag_rapport.generate(source, destination)
                write.assert_not_called()
                self.assertEqual(destination.read_bytes(), b"old PDF")
                lag_rapport.generate(source, destination, overwrite=True)
            self.assertEqual(destination.read_bytes(), b"new PDF")

    def test_output_created_during_export_is_preserved(self):
        source = SKILL / "assets/rapport-eksempel.json"
        with tempfile.TemporaryDirectory() as directory:
            destination = Path(directory) / "report.pdf"

            def write_report(path, data):
                path.write_bytes(b"finished report")
                destination.write_bytes(b"another report")

            with patch.object(lag_rapport, "write_format", side_effect=write_report):
                with self.assertRaisesRegex(FileExistsError, "--overwrite"):
                    lag_rapport.generate(source, destination)
            self.assertEqual(destination.read_bytes(), b"another report")
            self.assertEqual(list(Path(directory).iterdir()), [destination])

    def test_decimal_input_is_checked_before_binary_rounding(self):
        for token in ("1.00000000000000001", "1e-400", "1e400"):
            with self.subTest(token=token), self.assertRaises(ValueError):
                json.loads(token, parse_float=lag_rapport.read_decimal)
        self.assertEqual(json.loads("-1.25", parse_float=lag_rapport.read_decimal), -1.25)

    def test_missing_measurements_need_a_deliberate_policy(self):
        data = {**self.data, "rows": [["A", 0, None]]}
        for invalid in ("", "interpolate", "reject", None):
            with self.assertRaises(ValueError):
                lag_rapport.validate({**data, "missing": invalid})
        self.assertEqual(lag_rapport.validate({**data, "missing": "blank"})["rows"], [["A", 0, None]])
        for invalid in (False, "0", "", "N/A"):
            with self.assertRaises(ValueError):
                lag_rapport.validate({**data, "missing": "blank", "rows": [["A", 0, invalid]]})
