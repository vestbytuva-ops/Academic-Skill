"""Locate short passages in authorized local WebVTT or SubRip captions, offline."""

import argparse
from bisect import bisect_right
from collections import defaultdict
from dataclasses import dataclass
from html import unescape
import json
from pathlib import Path
import re

from kildetekst import normalized, quote_pattern


# Capture the original precision. Neither a cue boundary nor a highlight identifies
# the precise moment a particular word was spoken.
CLOCK = re.compile(r"(?:(?P<h>[0-9]{2,}):)?(?P<m>[0-5][0-9]):(?P<s>[0-5][0-9])(?P<sep>[.,])(?P<ms>[0-9]{3})")
TIMING = re.compile(r"(\S+)[ \t]+-->[ \t]+(\S+)(?:[ \t]+(.*))?")
TAG = re.compile(r"</?(?:b|i|u|c|v|lang|ruby|rt|font)(?:\.[^\s<>]+)?(?:[ \t]+[^<>]*)?>"
                 r"|<(?:[0-9]{2,}:)?[0-5][0-9]:[0-5][0-9]\.[0-9]{3}>", re.I)


def milliseconds(value, kind=None):
    match = CLOCK.fullmatch(value) if isinstance(value, str) else None
    if (not match or (kind == "vtt" and match["sep"] != ".")
            or (kind == "srt" and (match["sep"] != "," or not match["h"]))):
        raise ValueError("Expected a caption timestamp such as 00:01:02.350 (SRT 00:01:02,350)")
    return ((int(match["h"] or 0) * 60 + int(match["m"])) * 60 + int(match["s"])) * 1000 + int(match["ms"])


def timestamp(ms):
    seconds, fraction = divmod(ms, 1000)
    minutes, seconds = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d}.{fraction:03d}"


def window(start, end):
    first, last = milliseconds(start), milliseconds(end)
    if first >= last:
        raise ValueError("The end of the interval must follow its start")
    return first, last


@dataclass(frozen=True)
class Cue:
    start: int
    end: int
    body: str
    multiple_voices: bool


def parse(content, kind):
    if kind not in ("vtt", "srt"):
        raise ValueError("Choose an authorized UTF-8 .vtt or .srt caption file")
    if "\x00" in content or "\ufffd" in content:
        raise ValueError("Unreliable caption encoding. Supply a clean UTF-8 track")
    content = content.removeprefix("\ufeff").replace("\r\n", "\n").replace("\r", "\n").strip("\n")
    blocks = re.split(r"\n(?:[ \t]*\n)+", content)
    if kind == "vtt":
        header = blocks.pop(0)
        if not re.fullmatch(r"WEBVTT(?:[ \t].*)?", header.split("\n")[0]) or "-->" in header:
            raise ValueError("Expected WEBVTT header followed by a blank line")
        if "X-TIMESTAMP-MAP" in header:
            raise ValueError("Use a complete track aligned to the video, not a mapped stream segment")
    cues = []
    for block in blocks:
        lines = block.split("\n")
        number = len(cues) + 1
        if kind == "vtt" and (re.match(r"^NOTE(?:[ \t]|$)", lines[0]) or lines[0] in ("STYLE", "REGION")):
            if "-->" in block:
                raise ValueError(f"Unexpected timing in metadata before cue {number}")
            continue
        if kind == "srt":
            if not re.fullmatch(r"[0-9]+", lines[0].strip()):
                raise ValueError(f"Expected an SRT counter before cue {number}")
            lines.pop(0)
        elif "-->" not in lines[0]:
            lines.pop(0)  # Optional WebVTT identifier.
        timing = TIMING.fullmatch(lines.pop(0).strip()) if lines else None
        if not timing or not lines or (kind == "srt" and timing[3]) or any("-->" in line for line in lines):
            raise ValueError(f"Invalid or missing timing or content at cue {number}")
        start, end = (milliseconds(timing[i], kind) for i in (1, 2))
        if start >= end or (cues and start < cues[-1].start):
            raise ValueError(f"Check cue order and duration at cue {number}")
        payload = "\n".join(lines)
        multiple_voices = len(re.findall(r"<v(?:[. \t]|>)", payload, re.I)) > 1
        body = unescape(TAG.sub("", re.sub(r"</v>\s*<v(?=[. \t>])", "</v>\n<v", payload, flags=re.I)))
        if not normalized(body):
            raise ValueError(f"Empty cue {number}")
        cues.append(Cue(start, end, body, multiple_voices))
    if not cues:
        raise ValueError("No timed caption cues found")
    return cues


class Captions:
    def __init__(self, path):
        self.kind = path.suffix.lower()[1:]
        self.cues = parse(path.read_text(encoding="utf-8-sig"), self.kind)
        offsets, texts = [], []
        position = 0
        latest_end = 0
        self.overlaps = []
        for index, cue in enumerate(self.cues):
            if cue.start < latest_end:
                self.overlaps.append(index + 1)
            latest_end = max(latest_end, cue.end)
            offsets.append(position)
            texts.append(normalized(cue.body))
            position += len(texts[-1]) + 1
        self.offsets = offsets
        self.searchable = " ".join(texts)
        self.coverage = {"format": self.kind, "cues": len(self.cues), "first_start": timestamp(self.cues[0].start),
                         "last_end": timestamp(latest_end), "overlapping_cues": self.overlaps,
                         "checked": "caption_text_only"}

    def locate(self, quote, interval=None):
        needle = normalized(quote)
        if not needle:
            raise ValueError("Expected a non-empty passage")
        pattern = re.compile("(?=" + quote_pattern(needle).pattern + ")")
        selected, elsewhere = [], []
        for hit in pattern.finditer(self.searchable):
            i = bisect_right(self.offsets, hit.start()) - 1
            j = bisect_right(self.offsets, hit.start() + len(needle) - 1) - 1
            cues = self.cues[i:j + 1]
            first, last = cues[0].start, max(cue.end for cue in cues)
            item = {"first_cue": i + 1, "last_cue": j + 1, "start": timestamp(first), "end": timestamp(last)}
            if interval and not (interval[0] <= first and last <= interval[1]):
                item["partial"] = interval[0] < last and interval[1] > first
                elsewhere.append(item)
                continue
            if any(cue.multiple_voices for cue in cues):
                item["status"] = "multiple_voices"
            elif i != j:
                item["status"] = "cross_cue"
                if any(a.end != b.start for a, b in zip(cues, cues[1:])):
                    item["status"] = "discontinuous"
            else:
                item["status"] = "exact" if quote_pattern(quote).search(cues[0].body) else "normalized"
            selected.append(item)
        result = {"occurrences": len(selected), "ranges": selected[:10], "other_occurrences": len(elsewhere)}
        if not selected:
            result["other_ranges"] = elsewhere[:10]
            result["status"] = "wrong_time" if elsewhere else "not_found"
            if any(item["partial"] for item in elsewhere):
                result["status"] = "partial_window"
        elif len(selected) > 1:
            result["status"] = "ambiguous"
        else:
            result["status"] = selected[0]["status"]
        return result


def landmarks(track):
    # Unique full cues only. Exclude common short fragments and multi-voice cues.
    indices = defaultdict(list)
    for index, cue in enumerate(track.cues):
        key = normalized(cue.body)
        if sum(char.isalnum() for char in key) >= 12:
            indices[key].append(index)
    return {key: found[0] for key, found in indices.items()
            if len(found) == 1 and not track.cues[found[0]].multiple_voices}


def compare_tracks(first, second):
    """Compare candidate timing anchors, without deriving or applying a time map."""
    left, right = landmarks(first), landmarks(second)
    pairs = []
    offsets = []
    for key, i in left.items():
        if key not in right:
            continue
        j = right[key]
        a, b = first.cues[i], second.cues[j]
        start_delta, end_delta = b.start - a.start, b.end - a.end
        pairs.append({"first_cue": i + 1, "second_cue": j + 1,
                      "first_start": timestamp(a.start), "second_start": timestamp(b.start),
                      "start_delta_ms": start_delta, "end_delta_ms": end_delta})
        offsets.extend([start_delta, end_delta])
    if len(pairs) < 2:
        status = "insufficient"
    elif any(p["second_cue"] > q["second_cue"] for p, q in zip(pairs, pairs[1:])):
        status = "reordered"
    elif min(offsets) != max(offsets):
        status = "varying"
    elif first.overlaps or second.overlaps:
        status = "overlap_review"
    else:
        status = "consistent_sample"
    indices = range(len(pairs)) if len(pairs) <= 10 else [i * (len(pairs) - 1) // 9 for i in range(10)]
    return {"status": status, "anchors": len(pairs), "sample": [pairs[i] for i in indices],
            "min_delta_ms": min(offsets, default=None), "max_delta_ms": max(offsets, default=None)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("captions", type=Path)
    method = parser.add_mutually_exclusive_group()
    method.add_argument("--find", help="Locate this case-sensitive text without printing caption contents")
    method.add_argument("--compare", type=Path, help="Compare distinct shared cues with another local edition")
    parser.add_argument("--window", nargs=2, metavar=("START", "END"), help="Require entire cues in this interval")
    args = parser.parse_args()
    if args.window and args.find is None:
        parser.error("--window needs --find")
    try:
        track = Captions(args.captions)
        result = {"coverage": track.coverage}
        if args.compare:
            other = Captions(args.compare)
            result["other_coverage"] = other.coverage
            result["comparison"] = compare_tracks(track, other)
        if args.find is not None:
            result["match"] = track.locate(args.find, window(*args.window) if args.window else None)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2))
    if "comparison" in result and result["comparison"]["status"] != "consistent_sample":
        raise SystemExit(1)
    if "match" in result and result["match"]["status"] != "exact":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
