"""Test the printed review, the visible check marks and the answers returned for scoring."""
from copy import deepcopy
from io import BytesIO
from pathlib import Path
import unittest

from pypdf import PdfReader, PdfWriter

from tools import review_sheet as sheet
from tools import outcomes, blind_review


class ReviewSheet(unittest.TestCase):
    def setUp(self):
        self.packet = sheet.example()
        self.saved = (Path(__file__).resolve().parents[1] / "docs/review-form.nb.pdf").read_bytes()

    def test_page_geometry_and_blank_fields_are_separate_and_unmarked(self):
        stamp, labels = sheet.template(self.packet)
        for src in (self.saved, sheet.form(self.packet)):
            pdf = PdfReader(BytesIO(src))
            self.assertEqual(len(pdf.pages), len(self.packet["items"]))
            fields = pdf.get_fields()
            self.assertEqual(len(fields), 80)
            self.assertTrue(all(name.startswith(stamp + "-") and not f.get("/V") for name, f in fields.items()))
            for task, page in zip(labels, pdf.pages):
                self.assertIn(labels[task]["title"], page.extract_text())
                annotations = [a.get_object() for a in page["/Annots"]]
                self.assertEqual(len(annotations), 18)
                rects = set()
                for item in annotations:
                    self.assertEqual(item["/Subtype"], "/Widget")
                    rect = tuple(item["/Rect"])
                    self.assertNotIn(rect, rects)
                    rects.add(rect)
                    self.assertTrue(0 < rect[0] < rect[2] < page.mediabox.width)
                    self.assertTrue(0 < rect[1] < rect[3] < page.mediabox.height)
                    self.assertIn("/N", item["/AP"])
                    if item.get("/FT") == "/Btn":
                        self.assertEqual(item["/AS"], "/Off")
                        self.assertTrue(item["/AP"]["/N"]["/Off"].get_data())
            with self.assertRaises(ValueError):
                sheet.decisions(self.packet, src)

    def test_round_trip_preserves_both_checkbox_values_and_norwegian_explanations(self):
        reader = PdfReader(BytesIO(self.saved))
        fields = {k: ("Øving med æ, ø og å." if f["/FT"] == "/Tx" else
                      "/nei" if k.endswith("-diagnostic") else "/ja")
                  for k, f in reader.get_fields().items()}
        writer = PdfWriter()
        writer.clone_document_from_reader(reader)
        writer.update_page_form_field_values(None, fields, auto_regenerate=False)
        target = BytesIO()
        writer.write(target)
        result = sheet.decisions(self.packet, target.getvalue())
        saved = PdfReader(target)
        self.assertEqual({key: item.get("/V") for key, item in saved.get_fields().items()}, fields)
        for page in saved.pages:
            selected = 0
            for ref in page["/Annots"]:
                widget = ref.get_object()
                if widget.get("/FT") == "/Btn":
                    status = widget["/AS"]
                    self.assertTrue(widget["/AP"]["/N"][status].get_data())
                    if status != "/Off":
                        selected += 1
                        self.assertEqual(status, widget["/Parent"]["/V"])
                else:
                    self.assertTrue(widget["/AP"]["/N"].get_data())
            self.assertEqual(selected, 8)
        for task, row in result["items"].items():
            for letter, answer in row["answers"].items():
                self.assertEqual(answer["text"], self.packet["items"][task]["answers"][letter]["text"])
                self.assertEqual(answer["reason"], "Øving med æ, ø og å.")
                self.assertEqual(answer["decisions"], {k: k != "diagnostic" for k in row["criteria"]})
        versions = {arm: outcomes.read(sheet.PILOT / (arm + ".json")) for arm in blind_review.ARMS}
        report = blind_review.assess(blind_review.cases(), versions, outcomes.read(sheet.PILOT / "key.json"),
                                     result, "other")
        self.assertEqual(report["results"]["candidate"]["criteria_met"], 31)
        different = deepcopy(self.packet)
        different["items"]["stemme"]["answers"]["A"]["text"] = "Another answer."
        with self.assertRaises(ValueError):
            sheet.decisions(different, target.getvalue())

    def test_filled_packet_and_overlong_responses_are_rejected(self):
        with self.assertRaises(ValueError):
            sheet.form(outcomes.read(sheet.PILOT / "review.json"))
        self.packet["items"]["stemme"]["answers"]["A"]["text"] = "Dette er et langt svar. " * 140
        with self.assertRaises(ValueError):
            sheet.form(self.packet)
