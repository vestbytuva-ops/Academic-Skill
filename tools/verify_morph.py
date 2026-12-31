"""Optional Windows integration test for the bundled, editable presentation example."""

import argparse
import json
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "academic-skill"
SCRIPTS = SKILL / "scripts"
MODES = ("none", "fade", "morph")
TIMES = (1250, 1550, *range(1850, 3000, 100))
EDIT = "How could we test this in a classroom?"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def measure(path):
    """Count pixels of the teal focus value in a strip empty at both endpoints."""
    from PIL import Image

    with Image.open(path) as image:
        require(image.size == (960, 540), "Unexpected frame dimensions")
        rgb = image.convert("RGB")
    counts = [0] * rgb.width
    pixels = rgb.load()
    for y in range(rgb.height):
        for x in range(rgb.width):
            red, green, _ = pixels[x, y]
            if green - red > 55 and red < 165:
                counts[x] += 1
    n = sum(counts)
    return {
        "teal_pixels": n, "between": sum(counts[201:350]),
        "mean_x": round(sum(i * v for i, v in enumerate(counts)) / n, 1) if n else None,
    }


def check_movement(frames):
    # A cross-fade can move the centroid. Require ink between the endpoints, too.
    for mode in MODES:
        first, last = frames[mode][TIMES[0]], frames[mode][TIMES[-1]]
        require(first["teal_pixels"] > 1000 and last["teal_pixels"] > 1000, f"{mode}: missing endpoint")
        require(first["mean_x"] > 400 and last["mean_x"] < 160, f"{mode}: unexpected endpoint")
        require(max(first["between"], last["between"]) < 50, f"{mode}: occupied test strip")
        peak = max(f["between"] for f in frames[mode].values())
        if mode == "morph":
            require(peak > 1000, "Morph did not move visible text through the test strip")
        else:
            require(peak < 50, f"Unexpected movement in {mode} control")


def inspect_copy(path, mode, route=False):
    from pptx import Presentation

    with ZipFile(path) as z:
        require(z.testzip() is None, f"Corrupt package: {path.name}")
    report = subprocess.run([sys.executable, str(SCRIPTS / "animate_powerpoint.py"), "inspect", str(path)],
                            check=True, capture_output=True, text=True)
    slides = json.loads(report.stdout)["slides"]
    require(len(slides) == (9 if route else 6), "Unexpected page count")
    focus = "!!TimeGap" if route else "!!Delayed"
    require(slides[2]["morph_pairs"] == {focus: "candidate"}, "PowerPoint lost the focus pair")
    require(all(not s["has_transition"] for i, s in enumerate(slides) if i != 2), "Unexpected extra motion")
    entry = slides[2]["transition_info"]
    if mode == "none":
        require(entry is None, "Static control has a transition")
    else:
        require(entry and entry["effect"] == mode and entry.get("fallback") == "fade", "Transition changed")
        if mode == "morph":
            require(entry.get("option") == "byObject", "Unexpected Morph option")
    deck = Presentation(path)
    controls = [{shape.name: shape for shape in slide.shapes} for slide in deck.slides]
    if route:
        plan = json.loads((SKILL / "assets/research/route-study.json").read_text(encoding="utf-8"))
        table = controls[5]["Evidence comparison"].table
        require((table.cell(1, 0).text, table.cell(3, 2).text) == ("Group size", "2 in 3"),
                "The native cell edits were lost")
        require(controls[4]["Exhibit"].chart.series[0].values == (8, 6.5), "Chart data changed")
        require(all(controls[i][focus].text == "−1.5" for i in (1, 2)), "Focus sign or value changed")
        for number, row in enumerate(plan["slides"], 1):
            exhibit = next(row[key] for key in ("focus", "chart", "layout") if key in row)
            require(exhibit["location"] in controls[number]["Exhibit source"].text, "Visible locator changed")
            require(row["notes"] in deck.slides[number].notes_slide.notes_text_frame.text, "Lost speaker notes")
        return entry
    require(controls[4]["Prompt"].text == EDIT, "The PowerPoint edit was lost")
    require(controls[3]["Exhibit"].chart.series[0].values == (59, 54, 53, 50), "Chart data changed")
    require(all(controls[i]["!!Delayed"].text == "53%" for i in (1, 2)), "Focus value changed")
    doi = "https://doi.org/10.1002/acp.3899"
    require(doi in deck.slides[2].notes_slide.notes_text_frame.text, "Notes lost their source")
    runs = controls[5]["Bibliography"].text_frame.paragraphs[0].runs
    require(any(run.hyperlink.address == doi for run in runs), "Bibliography link was lost")
    return entry


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="A new folder for local PPTX, MP4, image and JSON results")
    parser.add_argument("--route", action="store_true", help="Test the route study with a chart and table edits")
    args = parser.parse_args()
    if sys.platform != "win32":
        parser.error("Requires Windows, Windows PowerShell 5.1 and desktop Microsoft PowerPoint")
    folder = args.output.resolve()
    folder.mkdir(exist_ok=False)
    source = "route-study.json" if args.route else "evidence-talk.json"
    for mode in MODES:
        subprocess.run([sys.executable, str(SCRIPTS / "lag_fagpresentasjon.py"),
                        str(SKILL / "assets/research" / source), str(folder / f"{mode}.pptx"),
                        "--motion", mode], check=True)
    # PowerPoint COM and the Windows media decoder use separate PowerShell sessions.
    command = ["powershell.exe", "-NoProfile", "-NonInteractive", "-File",
               str(ROOT / "tools/render_morph.ps1"), str(folder), ",".join(map(str, TIMES)), EDIT]
    if args.route:
        command.append("-Route")
    subprocess.run(command, check=True)
    subprocess.run([*command, "-DecodeOnly"], check=True)
    settings = json.loads((folder / "office.json").read_text(encoding="utf-8-sig"))
    frames = {}
    for mode in MODES:
        settings[mode]["after_save"] = inspect_copy(folder / f"{mode}-office.pptx", mode, args.route)
        frames[mode] = {t: measure(folder / f"{mode}-{t}.jpg") for t in TIMES}
        print(mode, "peak between endpoints", max(f["between"] for f in frames[mode].values()))
    with (folder / "measurements.json").open("x", encoding="utf-8") as output:
        json.dump({"office": settings, "frames": frames}, output, indent=2)
    check_movement(frames)
    print(f"Checked {len(TIMES) * len(MODES)} frames and three editable copies in {folder}")


if __name__ == "__main__":
    main()
