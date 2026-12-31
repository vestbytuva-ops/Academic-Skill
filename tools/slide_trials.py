"""Run fixed local slide exercises. Desktop rendering is opt-in and limited to our synthetic plans."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/academic-skill"
PLANS = {"route": SKILL / "assets/research/route-study.json",
         **{key: ROOT / "tests/slide-plans" / (key + ".json") for key in ("ja", "ar", "nn")}}


def exercise(name, source, folder, powerpoint=False):
    folder.mkdir()
    plan = json.loads(source.read_text(encoding="utf-8"))
    target = folder / "deck.pptx"
    run = [sys.executable, "-B", "-X", "utf8"]
    if name == "clipped":
        plan["slides"][0]["title"] = "A deliberate overflow " * 25
        source = folder / "too-long.json"
        source.write_text(json.dumps(plan, ensure_ascii=False), encoding="utf-8")
    subprocess.run([*run, SKILL / "scripts/lag_fagpresentasjon.py", source, target], check=True)
    verify = [*run, SKILL / "scripts/check_slides.py", target]
    if powerpoint:
        subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-File",
                        ROOT / "tools/measure_slides.ps1", "-Deck", target, "-OutputFolder", folder / "office"],
                       check=True)
        verify += ["--measurements", folder / "office/bounds.json"]
    result = subprocess.run(verify, stdout=subprocess.PIPE, check=False)
    if result.returncode not in (0, 1):
        raise ValueError(f"Could not inspect {name}")
    report = json.loads(result.stdout)
    (folder / "report.json").write_bytes(result.stdout)
    if name == "clipped":
        if not any(item["problem"] == "text_overflow" and item["slide"] == 2 for item in report["issues"]):
            raise ValueError("The deliberate overflow did not trigger the native check")
    elif report["issues"]:
        raise ValueError(f"{name} needs review. See its report.json")
    if powerpoint:
        exports = list((folder / "office").glob("slide-*.png"))
        if len(exports) != report["slides"] or any(not path.stat().st_size for path in exports):
            raise ValueError("The PowerPoint export set is incomplete")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path, help="New folder outside the repository")
    parser.add_argument("--powerpoint", action="store_true", help="Render and measure with Windows desktop PowerPoint")
    args = parser.parse_args()
    if args.powerpoint and sys.platform != "win32":
        parser.error("Native bounds require Windows PowerPoint")
    folder = args.destination.resolve()
    if folder.is_relative_to(ROOT) or folder.exists():
        parser.error("Choose a new folder outside the repository")
    folder.mkdir()
    exercises = dict(PLANS)
    if args.powerpoint:
        exercises["clipped"] = PLANS["route"]
    failures = []
    for key, source in exercises.items():
        try:
            report = exercise(key, source, folder / key, args.powerpoint)
            print(key, report["slides"], "slides.", report.get("powerpoint", "Structural checks only"))
        except (subprocess.CalledProcessError, OSError, ValueError) as exc:
            failures.append(key)
            print(exc, file=sys.stderr)
    if failures:
        parser.error("Inspect the reports for " + ", ".join(failures))


if __name__ == "__main__":
    main()
