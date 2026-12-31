"""Optional local OCR. Scores are recognition hints, never verification of an excerpt."""
import csv
from io import StringIO
import json
import math
import os
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory, TemporaryFile

from scan_evidence import fingerprint, program


def run_local(command):
    with TemporaryDirectory() as folder, TemporaryFile() as target:
        process = subprocess.run(command, stdin=subprocess.DEVNULL, stdout=target, stderr=subprocess.DEVNULL,
                                 cwd=folder, timeout=60)
        if process.returncode or target.tell() > 4 * 1024 * 1024:
            raise ValueError("OCR failed or output too large")
        target.seek(0)
        return target.read().decode("utf-8-sig")


def tsv_words(output):
    reader = csv.DictReader(StringIO(output), delimiter="\t", quoting=csv.QUOTE_NONE)
    needed = {"level", "block_num", "par_num", "line_num", "conf", "text", "left", "top", "width", "height"}
    if not needed.issubset(reader.fieldnames or []):
        raise ValueError("Unexpected Tesseract output")
    result = []
    for row in reader:
        if None in row or any(row[k] is None for k in needed):
            raise ValueError("Incomplete OCR row")
        if row["level"] != "5" or not row["text"].strip():
            continue
        score = float(row["conf"])
        if not math.isfinite(score) or not 0 <= score <= 100:
            raise ValueError("Invalid word confidence")
        left, top, width, height = (int(row[k]) for k in ("left", "top", "width", "height"))
        if left < 0 or top < 0 or min(width, height) <= 0:
            raise ValueError("Unexpected word bounds")
        result.append({"text": row["text"], "confidence": score, "box": [left, top, left + width, top + height],
                       "line": ".".join(row[k] for k in ("block_num", "par_num", "line_num"))})
    return result


def windows_words(payload):
    """WinRT provides boxes in the deskewed frame and no word-level confidence."""
    words = []
    for raw in payload["words"]:
        left, top, right, bottom = raw["box"]
        if (any(type(n) not in (float, int) or not math.isfinite(n) for n in raw["box"])
                or not isinstance(raw["text"], str) or not raw["text"].strip()
                or not (0 <= left < right and 0 <= top < bottom)):
            raise ValueError("Invalid Windows word bounds")
        words.append({"text": raw["text"], "line": raw["line"], "box": raw["box"],
                      "angle": payload.get("angle"), "confidence": None})
    return words


def recognize(crop, engine, language, executable=None):
    if engine == "windows":
        if os.name != "nt" or not re.fullmatch(r"[a-zA-Z]{2,8}(?:-[a-zA-Z0-9]{1,8})*", language):
            raise ValueError("Windows OCR needs an installed language")
        shell = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
        bridge = Path(__file__).resolve().with_name("windows_ocr.ps1")
        payload = json.loads(run_local([str(shell), "-NoProfile", "-NonInteractive", "-File", str(bridge),
                                        "-Image", str(crop.resolve()), "-Language", language]))
        return windows_words(payload), payload["language"]
    if engine == "tesseract":
        if not re.fullmatch(r"[a-zA-Z0-9_]{2,24}(?:\+[a-zA-Z0-9_]{2,24}){0,3}", language):
            raise ValueError("Choose installed Tesseract language codes")
        tool = program(executable, engine)
        if not tool:
            raise ValueError("Supply an absolute Tesseract path")
        command = [str(tool), str(crop.resolve()), "stdout", "-l", language, "--psm", "6", "tsv"]
        return tsv_words(run_local(command)), language
    raise ValueError("Unknown OCR engine")


def annotate(report, directory, engine, language, executable=None):
    """Use only crops produced in the current extraction. Do not read a path from a saved report."""
    number = 0
    for page in report["pages"]:
        scores = []
        words = 0
        for item in page["regions"]:
            number += 1
            item["ocr_status"] = "not_requested" if engine == "none" else "no_crop"
            if engine == "none" or "crop" not in item:
                continue
            crop = directory / f"region-{number:03d}.png"
            if crop.is_symlink() or fingerprint(crop) != item["crop_sha256"]:
                raise ValueError("Changed crop")
            try:
                readings, used = recognize(crop, engine, language, executable)
                width, height = (item["pixels"][i + 2] - item["pixels"][i] for i in (0, 1))
                if any(w["box"][2] > width or w["box"][3] > height for w in readings):
                    raise ValueError("Word outside region")
            except (OSError, ValueError, TypeError, AttributeError, KeyError, OverflowError, csv.Error,
                    subprocess.TimeoutExpired):
                item["ocr_status"] = "unavailable_or_failed"
                continue
            if not readings:
                item["ocr_status"] = "no_words"
                continue
            values = [w["confidence"] for w in readings if w["confidence"] is not None]
            scores.extend(values)
            words += len(readings)
            item.update(ocr_status="needs_visual_review", method=engine, engine_language=used,
                        words=readings, confidence=round(sum(values) / len(values), 2) if values else None)
        page["ocr_words"] = words
        page["confidence"] = round(sum(scores) / len(scores), 2) if scores else None
        page["scored_words"] = len(scores)
    return report
