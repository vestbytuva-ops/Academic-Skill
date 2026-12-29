"""Boundary checks for authorized, local, timed caption tracks."""

import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

SKILL = Path(__file__).resolve().parents[1] / "skills" / "academic-skill"
with patch.object(sys, "path", [str(SKILL / "scripts"), *sys.path]):
    import videotekst as video


class CaptionSearch(unittest.TestCase):
    def setUp(self):
        self.root = SKILL / "assets/research"
        self.en = video.Captions(self.root / "seminar.srt")
        self.nb = video.Captions(self.root / "seminar.vtt")

    def test_time_round_trip_and_invalid_ranges(self):
        for ms in (0, 1, 999, 1000, 59999, 3600000, 360000001):
            self.assertEqual(video.milliseconds(video.timestamp(ms)), ms)
        for value in ("1:02", "01:02:60.000", "01:60:01.000", "-01:01.000", 12, "12:02.05", None):
            with self.subTest(value=value), self.assertRaises(ValueError):
                video.milliseconds(value)
        with self.assertRaises(ValueError):
            video.window("01:00.000", "01:00.000")

    def test_exact_time_and_ambiguous_refrain(self):
        for track, quote in [(self.en, "We did not measure grades."), (self.nb, "Vi målte ikke karakterer.")]:
            self.assertEqual(track.locate(quote)["status"], "ambiguous")
            result = track.locate(quote, video.window("00:07.250", "00:10.500"))
            self.assertEqual(result["status"], "exact")
            self.assertEqual(result["ranges"][0]["first_cue"], 3)
            self.assertEqual(result["other_occurrences"], 1)
            self.assertEqual(track.locate(quote, (7251, 10500))["status"], "partial_window")
            self.assertEqual(track.locate(quote, (4000, 7250))["status"], "wrong_time")
            self.assertEqual(track.coverage["last_end"], "00:00:17.000")

    def test_boundaries_and_cross_cue_review(self):
        self.assertEqual(self.en.locate("teen")["status"], "not_found")
        self.assertEqual(self.nb.locate("undersøkelsen. Vi")["status"], "cross_cue")
        self.assertEqual(self.nb.locate("undersøkelsen? Ni")["status"], "discontinuous")
        self.assertEqual(self.nb.locate("Forsker")["status"], "not_found")
        self.assertEqual(self.nb.locate("Fictional")["status"], "not_found")
        self.assertEqual(self.nb.locate("Vi målte karakterer.")["status"], "not_found")

    def test_utf8_bom_metadata_and_multiline(self):
        data = ("\ufeffWEBVTT example\r\n\r\nSTYLE\r\n::cue { color: red }\r\n\r\n"
                "NOTE hidden\r\nhidden\r\n\r\nA\r\n01:00:01.000 --> 01:01:04.000 line:0%\r\n"
                "<v Teacher><c.a>Øst</c> &amp;\r\nvest</v>\r\n\r\n"
                "01:00:03.000 --> 01:00:04.000\r\n<i>Ja</i>\r\n")
        with TemporaryDirectory() as root:
            path = Path(root) / "c.vtt"
            path.write_bytes(data.encode())
            track = video.Captions(path)
            self.assertEqual(track.coverage["overlapping_cues"], [2])
            self.assertEqual(track.coverage["last_end"], "01:01:04.000")
            self.assertEqual(track.locate("Øst & vest")["status"], "normalized")
            self.assertEqual(track.locate("vest Ja")["status"], "discontinuous")
            self.assertEqual(track.locate("hidden")["status"], "not_found")

    def test_do_not_merge_speakers(self):
        with TemporaryDirectory() as root:
            path = Path(root) / "voices.vtt"
            path.write_text("WEBVTT\n\n00:01.000 --> 00:03.000\n<v A>No</v><v B>Yes</v>", encoding="utf-8")
            track = video.Captions(path)
            self.assertEqual(track.locate("NoYes")["status"], "not_found")
            self.assertEqual(track.locate("No Yes")["status"], "multiple_voices")

    def test_reject_lossy_input_and_unaligned_tracks(self):
        for block in ("", "00:01.000 --> 00:01.000\nX", "00:01.000 --> 00:01.100\n",
                      "01:02.300 --> 01:04.000\nabc\n01:03.000 --> 01:04.000\nx",
                      "00:02.000 --> 00:02.200\nx\n\n00:01.000 --> 00:02.000\ny",
                      "00:02.000 --> 00:02.200\n\ufffd", "00:02.000 --> 00:02.200\n\x00"):
            with self.subTest(block=block), self.assertRaises(ValueError):
                video.parse("WEBVTT\n\n" + block, "vtt")
        for header in ("", "WEBVTT\nX-TIMESTAMP-MAP=LOCAL:00:00:00.000,MPEGTS:900000"):
            with self.assertRaises(ValueError):
                video.parse(header + "\n\n00:01.000 --> 00:02.000\nX", "vtt")
        with self.assertRaises(ValueError):
            video.parse("00:00:01,000 --> 00:00:02,000\nText", "srt")

    def test_no_quote_or_caption_in_cli_results(self):
        command = [sys.executable, "-S", str(SKILL / "scripts/videotekst.py"), str(self.root / "seminar.srt")]
        for terms, code in [([], 0), (["--find", "Nine"], 0), (["--find", "grades"], 1),
                            (["--find", "Nine", "--window", "00:00.000", "00:02.000"], 1)]:
            proc = subprocess.run([*command, *terms], capture_output=True)
            self.assertEqual(proc.returncode, code)
            self.assertEqual(json.loads(proc.stdout)["coverage"]["cues"], 4)
            self.assertNotIn(b"Nine", proc.stdout)
            self.assertNotIn(b"grades", proc.stdout)


if __name__ == "__main__":
    unittest.main()
