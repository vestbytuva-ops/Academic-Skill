"""Exercise the PowerPoint tool through its command-line entry point."""

import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from xml.etree import ElementTree as ET
from zipfile import ZipFile


SKILL = Path(__file__).resolve().parents[1] / "skills" / "academic-skill"
P = "http://schemas.openxmlformats.org/presentationml/2006/main"
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
REL = "http://schemas.openxmlformats.org/package/2006/relationships"
MC = "http://schemas.openxmlformats.org/markup-compatibility/2006"
P14 = "http://schemas.microsoft.com/office/powerpoint/2010/main"
P159 = "http://schemas.microsoft.com/office/powerpoint/2015/09/main"
NS = {"p": P, "mc": MC, "p159": P159}
SLIDE_ORDER = (8, 2, 4, 3)


def slide_xml(names):
    shapes = "".join(
        f'<p:sp><p:nvSpPr><p:cNvPr id="{i}" name="{name}"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr>'
        '<p:spPr/></p:sp>' for i, name in enumerate(names, 2)
    )
    return (
        f'<p:sld xmlns:p="{P}" xmlns:mc="{MC}" xmlns:keep="urn:test" mc:Ignorable="keep">'
        '<p:cSld><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/>'
        f'</p:nvGrpSpPr><p:grpSpPr/>{shapes}</p:spTree></p:cSld>'
        '<p:extLst><p:ext uri="urn:test"><keep:marker/></p:ext></p:extLst></p:sld>'
    )


def slide_part(number):
    return f"ppt/slides/slide{number}.xml"


class PowerPointMotion(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.directory = Path(temp.name)
        self.source = self.directory / "original.pptx"
        self.output = self.directory / "animated.pptx"
        self.plan = self.directory / "plan.json"
        self.example = SKILL / "assets/powerpoint-animasjonsplan.json"
        records = (
            ("Spørsmål", "!!Utvalg"),
            ("Måleserie", "Måleenhet", "Funn", "!!Utvalg"),
            ("Foreløpig utsagn", "Avgrenset konklusjon"),
            ("Lik", "Lik"),
        )
        ids = "".join(f'<p:sldId id="{i}" r:id="rId{n}"/>' for i, n in enumerate(SLIDE_ORDER, 256))
        rels = "".join(
            f'<Relationship Id="rId{n}" Type="{R}/slide" Target="slides/slide{n}.xml"/>'
            for n in sorted(SLIDE_ORDER)
        )
        with ZipFile(self.source, "w") as package:
            package.writestr("ppt/presentation.xml", f'<p:presentation xmlns:p="{P}" xmlns:r="{R}">'
                             f'<p:sldIdLst>{ids}</p:sldIdLst></p:presentation>')
            package.writestr("ppt/_rels/presentation.xml.rels", f'<Relationships xmlns="{REL}">{rels}</Relationships>')
            for n, names in zip(SLIDE_ORDER, records):
                package.writestr(slide_part(n), slide_xml(names))
            package.writestr("ppt/media/untouched.dat", b"original bytes")

    def cli(self, *args, check=True):
        return subprocess.run(
            [sys.executable, str(SKILL / "scripts/animate_powerpoint.py"), *map(str, args)],
            check=check, capture_output=True, encoding="utf-8",
        )

    def write_plan(self, slides):
        self.plan.write_text(json.dumps({"slides": slides}), encoding="utf-8")

    def test_native_timing_and_transitions_follow_presentation_order(self):
        output = json.loads(self.cli("inspect", self.source).stdout)
        self.assertEqual(output["slides"][0]["shapes"][0], {"id": 2, "name": "Spørsmål"})
        self.assertFalse(output["slides"][1]["has_animation"])
        self.cli("apply", self.source, self.example, self.output)
        with ZipFile(self.output) as package, ZipFile(self.source) as original:
            self.assertIsNone(package.testzip())
            for part in set(original.namelist()) - {slide_part(n) for n in SLIDE_ORDER[:3]}:
                self.assertEqual(package.read(part), original.read(part))
            opening, result, closing = [
                ET.fromstring(package.read(slide_part(n))) for n in SLIDE_ORDER[:3]
            ]
        self.assertIsNotNone(opening.find(".//p:cond[@evt='onBegin']/p:tn[@val='2']", NS))
        self.assertEqual(
            [child.tag.split("}")[-1] for child in result],
            ["cSld", "AlternateContent", "timing", "extLst"],
        )
        self.assertEqual(result.get(f"{{{MC}}}Ignorable"), "keep")
        self.assertIsNotNone(result.find(".//{urn:test}marker"))
        morph = result.find("./mc:AlternateContent/mc:Choice/p:transition", NS)
        self.assertEqual(morph.get(f"{{{P14}}}dur"), "750")
        self.assertEqual(morph.find("p159:morph", NS).get("option"), "byObject")
        self.assertIsNotNone(result.find("./mc:AlternateContent/mc:Fallback/p:transition/p:fade", NS))
        self.assertIsNotNone(closing.find("./mc:AlternateContent/mc:Choice/p:transition/p:fade", NS))

        timing = result.find("p:timing", NS)
        ids = [node.get("id") for node in timing.findall(".//p:cTn", NS)]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(
            [effect.get("nodeType") for effect in timing.findall(".//p:cTn[@presetID]", NS)],
            ["clickEffect", "withEffect", "afterEffect"],
        )
        effects = timing.findall(".//p:animEffect", NS)
        self.assertEqual([effect.get("filter") for effect in effects], ["wipe(left)", "fade", "fade"])
        self.assertEqual([fx.find(".//p:spTgt", NS).get("spid") for fx in effects], ["2", "3", "4"])
        self.assertIsNotNone(timing.find(".//p:cond[@delay='580']", NS))
        self.assertIsNotNone(closing.find(".//p:animEffect[@transition='out']", NS))
        self.assertIsNotNone(closing.find(".//p:set/p:to/p:strVal[@val='hidden']", NS))

    def test_inspect_native_options_and_required_pairs(self):
        for option in ("byObject", "byWord", "byChar"):
            with self.subTest(option=option):
                target = self.directory / f"{option}.pptx"
                self.write_plan([{"slide": 2, "transition": {
                    "effect": "morph", "option": option, "match": ["!!Utvalg"]}}])
                self.cli("apply", self.source, self.plan, target)
                inspected = json.loads(self.cli("inspect", target).stdout)["slides"]
                self.assertEqual(inspected[1]["transition_info"],
                                 {"effect": "morph", "option": option, "duration_ms": 650, "fallback": "fade"})
                self.assertEqual(inspected[1]["morph_pairs"], {"!!Utvalg": "candidate"})
                self.assertEqual(inspected[2]["morph_pairs"], {"!!Utvalg": "missing"})
                with ZipFile(target) as package:
                    root = ET.fromstring(package.read(slide_part(2)))
                    self.assertEqual(root.find(".//p159:morph", NS).get("option"), option)
                    self.assertIsNotNone(root.find(".//mc:Fallback/p:transition/p:fade", NS))

    def test_invalid_options_and_missing_required_pair_preserve_destination(self):
        self.output.write_bytes(b"existing")
        for transition in ({"effect": "morph", "match": ["!!Absent"]},
                           {"effect": "morph", "match": []},
                           {"effect": "morph", "match": ["Utvalg"]},
                           {"effect": "morph", "match": ["!!Utvalg", "!!Utvalg"]},
                           {"effect": "morph", "option": "byLetter"},
                           {"effect": "fade", "option": "byWord"}):
            with self.subTest(transition=transition):
                self.write_plan([{"slide": 2, "transition": transition}])
                result = self.cli("apply", self.source, self.plan, self.output, check=False)
                self.assertNotEqual(result.returncode, 0)
                self.assertNotIn("Traceback", result.stderr)
                self.assertEqual(self.output.read_bytes(), b"existing")

    def test_reject_duplicate_cross_type_and_chart_pairs(self):
        self.write_plan([{"slide": 2, "transition": {"effect": "morph", "match": ["!!Utvalg"]}}])
        graphic = ('<p:graphicFrame><p:nvGraphicFramePr><p:cNvPr id="2" name="!!Utvalg"/>'
                   '</p:nvGraphicFramePr><p:graphicData uri="urn:test/chart"/></p:graphicFrame>')
        for issue in ("duplicate", "type_mismatch", "chart_cross_fades"):
            other = self.directory / f"{issue}.pptx"
            with ZipFile(self.source) as original, ZipFile(other, "w") as output:
                for part in original.namelist():
                    data = original.read(part)
                    if part in (slide_part(8), slide_part(2)):
                        if issue == "duplicate" and part == slide_part(2):
                            data = slide_xml(["!!Utvalg", "!!Utvalg"]).encode()
                        elif issue == "type_mismatch" and part == slide_part(8):
                            data = slide_xml(["!!Utvalg"]).replace("p:sp>", "p:pic>").encode()
                        elif issue == "chart_cross_fades":
                            data = slide_xml([]).replace("</p:spTree>", graphic + "</p:spTree>").encode()
                    output.writestr(part, data)
            result = self.cli("apply", other, self.plan, self.output, check=False)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(issue, result.stderr)
            self.assertFalse(self.output.exists())

    def test_each_new_click_gets_a_separate_timing_group(self):
        self.write_plan([{"slide": 1, "animations": [
            {"target": "Spørsmål", "start": "on-click", "delay_ms": 100},
            {"target": "!!Utvalg", "start": "on-click"},
        ]}])
        self.cli("apply", self.source, self.plan, self.output)
        with ZipFile(self.output) as package:
            root = ET.fromstring(package.read(slide_part(8)))
        groups = root.findall(".//p:cTn[@nodeType='mainSeq']/p:childTnLst/p:par/p:cTn", NS)
        self.assertEqual(len(groups), 2)
        for group, target_id in zip(groups, ("2", "3")):
            self.assertIsNotNone(group.find("p:stCondLst/p:cond[@delay='indefinite']", NS))
            self.assertIsNotNone(group.find(f".//p:animEffect//p:spTgt[@spid='{target_id}']", NS))

    def test_preserves_existing_components_without_requested_replacement(self):
        self.cli("apply", self.source, self.example, self.output)
        result = self.directory / "second.pptx"
        self.write_plan([{"slide": 2, "transition": {"effect": "fade"}}])
        rejected = self.cli("apply", self.output, self.plan, result, check=False)
        self.assertNotEqual(rejected.returncode, 0)
        self.assertIn("Existing transition", rejected.stderr)
        self.assertFalse(result.exists())
        self.cli("apply", self.output, self.plan, result, "--replace-existing")
        with ZipFile(result) as package, ZipFile(self.output) as previous:
            old = ET.fromstring(previous.read(slide_part(2)))
            new = ET.fromstring(package.read(slide_part(2)))
            self.assertEqual(ET.tostring(old.find("p:timing", NS)), ET.tostring(new.find("p:timing", NS)))
            self.assertIsNone(new.find(".//p159:morph", NS))

    def test_ambiguous_target_leaves_the_output_intact_and_id_can_disambiguate(self):
        original = self.source.read_bytes()
        self.output.write_bytes(b"preexisting output")
        slides = [{"slide": 1, "animations": [{"target": "Spørsmål"}]},
                  {"slide": 4, "animations": [{"target": "Lik"}]}]
        self.write_plan(slides)
        rejected = self.cli("apply", self.source, self.plan, self.output, check=False)
        self.assertNotEqual(rejected.returncode, 0)
        self.assertIn("Slide 4: Target 'Lik' is ambiguous", rejected.stderr)
        self.assertEqual(self.output.read_bytes(), b"preexisting output")
        slides[1]["animations"][0]["target"] = 3
        self.write_plan(slides)
        self.cli("apply", self.source, self.plan, self.output)
        with ZipFile(self.output) as package:
            new = ET.fromstring(package.read(slide_part(3)))
            self.assertIsNotNone(new.find(".//p:animEffect//p:spTgt[@spid='3']", NS))
        self.assertEqual(self.source.read_bytes(), original)


if __name__ == "__main__":
    unittest.main()
