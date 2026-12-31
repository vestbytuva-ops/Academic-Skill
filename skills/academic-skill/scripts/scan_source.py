"""Inspect explicitly selected page regions locally. A machine reading is always provisional."""
import argparse
import json
from pathlib import Path
import sys

from forskningsdata import read_json
import local_ocr
from scan_evidence import extract_regions, plan_regions, program


def collect(source, plan, destination, *, renderer=None, engine="none", language=None, executable=None):
    key, original, pages = plan_regions(plan)
    if engine not in ("none", "tesseract", "windows"):
        raise ValueError("Unknown OCR engine")
    if engine == "tesseract":
        if not language or not program(executable, "tesseract"):
            raise ValueError("Provide the installed Tesseract path and language")
    elif executable or engine == "none" and language:
        raise ValueError("OCR options require their matching engine")
    if not source.is_file():
        raise ValueError("Missing local source")
    program(renderer, "pdftoppm")
    destination.mkdir(mode=0o700)
    report = extract_regions(source, plan, destination, renderer=renderer)
    report["engine_requested"] = engine
    report["ocr_language_requested"] = language or original if engine != "none" else None
    local_ocr.annotate(report, destination, engine, language or original, executable)
    regions = [item for page in report["pages"] for item in page["regions"]]
    review = {"source": key, "source_sha256": report["source_sha256"], "regions": [
        {"id": region["id"], "excerpt": "", "checks": dict.fromkeys(region["checks"], "")} for region in regions
    ]}
    # The blank review intentionally does not copy a single machine-read word.
    for name, data in (("review-form.json", review), ("scan.json", report)):
        with (destination / name).open("x", encoding="utf-8", newline="\n") as output:
            json.dump(data, output, ensure_ascii=False, indent=2, allow_nan=False)
            output.write("\n")
    return {"pages": len(pages), "regions": len(regions),
            "crops": sum("crop" in r for r in regions),
            "regions_with_ocr": sum(bool(r.get("words")) for r in regions),
            "requires_visual_review": True}


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("source", type=Path, help="Authorized local PDF or single image")
    parser.add_argument("--plan", type=Path, required=True, help="Region plan JSON")
    parser.add_argument("--output", type=Path, required=True, help="New private folder for crops and review")
    parser.add_argument("--renderer", type=Path, help="Absolute path to installed pdftoppm for PDFs")
    parser.add_argument("--engine", choices=["none", "tesseract", "windows"], default="none")
    parser.add_argument("--ocr-language", help="Local engine language, e.g. nor or nb")
    parser.add_argument("--tesseract", type=Path, help="Absolute path to an installed Tesseract executable")
    args = parser.parse_args()
    try:
        result = collect(args.source, read_json(args.plan), args.output, renderer=args.renderer,
                         engine=args.engine, language=args.ocr_language, executable=args.tesseract)
    except (ValueError, TypeError, KeyError, OSError, RecursionError) as exc:
        parser.error("Check the source, pages, tool paths and new output folder. " + type(exc).__name__)
    print(json.dumps(result, sort_keys=True))
    if result["crops"] != result["regions"] or args.engine != "none" and result["regions_with_ocr"] < result["regions"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
