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

    def test_multiple_landmarks_can_disprove_a_constant_offset(self):
        changed = video.Captions(self.root / "seminar-edited.vtt")
        result = video.compare_tracks(self.nb, changed)
        self.assertEqual(result["status"], "varying")
        self.assertEqual(result["anchors"], 2)  # The repeated passage is unsuitable.
        self.assertEqual([r["start_delta_ms"] for r in result["sample"]], [1000, 3000])
        self.assertEqual(video.compare_tracks(changed, self.nb)["min_delta_ms"], -3000)
        self.assertNotIn("fjorten", json.dumps(result))
        self.assertEqual(video.compare_tracks(self.nb, self.en)["status"], "insufficient")

    def test_offsets_require_two_ordered_unique_anchors_and_matching_endpoints(self):
        def track(path, rows):
            body = "WEBVTT" + "".join(f"\n\n{video.timestamp(start)} --> {video.timestamp(end)}\n{line}"
                                      for start, end, line in rows)
            path.write_text(body, encoding="utf-8")
            return video.Captions(path)

        first, second = "Here is sentence one.", "Here is sentence two."
        with TemporaryDirectory() as root:
            path = Path(root) / "file.vtt"
            start = track(path, [(0, 900, first), (1000, 2000, second)])
            for rows, status in [
                ([(100, 1000, first), (1100, 2100, second)], "consistent_sample"),
                ([(100, 1000, first), (1100, 2000, second)], "varying"),
                ([(100, 1000, second), (1100, 2100, first)], "reordered"),
                ([(100, 1000, first)], "insufficient"),
                ([(100, 1000, first), (1100, 2100, second), (1500, 2600, "Noise")], "overlap_review"),
            ]:
                with self.subTest(status=status):
                    self.assertEqual(video.compare_tracks(start, track(path, rows))["status"], status)

    def test_large_comparison_keeps_endpoints_and_bounds_the_sample(self):
        with TemporaryDirectory() as root:
            path = Path(root) / "many.vtt"
            body = "WEBVTT" + "".join(f"\n\n{video.timestamp(i * 1000)} --> {video.timestamp(i * 1000 + 900)}"
                                      f"\nA unique sample sentence {i}" for i in range(51))
            path.write_text(body, encoding="utf-8")
            track = video.Captions(path)
            report = video.compare_tracks(track, track)
            self.assertEqual(report["status"], "consistent_sample")
            self.assertEqual(report["anchors"], 51)
            self.assertEqual(len(report["sample"]), 10)
            self.assertEqual(report["sample"][-1]["second_cue"], 51)

    def test_comparison_cli_is_bounded_and_omits_caption_text(self):
        command = [sys.executable, "-S", str(SKILL / "scripts/videotekst.py"), str(self.root / "seminar.vtt"),
                   "--compare", str(self.root / "seminar-edited.vtt")]
        result = subprocess.run(command, capture_output=True)
        self.assertEqual(result.returncode, 1)
        self.assertNotIn(b"fjorten", result.stdout)
        self.assertEqual(json.loads(result.stdout)["comparison"]["anchors"], 2)
        self.assertEqual(subprocess.run([*command, "--find", "X"], capture_output=True).returncode, 2)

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
