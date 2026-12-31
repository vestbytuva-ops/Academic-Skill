"""Preview and approve changes to an explicitly chosen local learning file."""

import argparse
from contextlib import contextmanager
from datetime import date
import hashlib
import json
import os
from pathlib import Path
import stat
import sys
import tempfile
import unicodedata

from forskningsdata import KEY, distinct_fields, invalid_constant, read_json


FORMAT = "academic-profile/1"
SKILL = Path(__file__).resolve().parents[1]
MAX_SIZE = 512_000
KINDS = ("voice", "feedback", "practice")
OUTCOMES = ("retry", "helped", "independent")


def check(condition):
    if not condition:
        raise ValueError("Invalid learning file or proposed change")


def phrase(value, limit=160):
    check(isinstance(value, str) and 0 < len(value) <= limit and value == value.strip())
    check(all(unicodedata.category(c) not in {"Cc", "Cs", "Zl", "Zp"} for c in value))
    return value


def identifier(value):
    check(KEY.fullmatch(phrase(value, 48)))
    return value


def validate_entry(entry):
    check(isinstance(entry, dict))
    kind = entry.get("kind")
    check(kind in KINDS)
    common = {"kind", "language", "genre", "subject", "note"}
    extra = {"date", "goal", "outcome", "next"} if kind == "practice" else {"basis"}
    check(set(entry) == common | extra)
    for field in ("language", "genre", "subject"):
        phrase(entry[field], 64)
    phrase(entry["note"])
    if kind == "practice":
        check(date.fromisoformat(entry["date"]).isoformat() == entry["date"])
        check(entry["outcome"] in OUTCOMES)
        phrase(entry["goal"], 80)
        phrase(entry["next"])
    else:
        check(entry["basis"] in (("stated", "sample", "repeated") if kind == "voice" else ("teacher",)))
    return entry


def validate(data):
    check(isinstance(data, dict) and set(data) == {"format", "revision", "enabled", "entries"})
    check(data["format"] == FORMAT and type(data["enabled"]) is bool)
    check(type(data["revision"]) is int and data["revision"] >= 1)
    entries = data["entries"]
    check(isinstance(entries, dict) and len(entries) <= 400)
    for key, entry in entries.items():
        identifier(key)
        validate_entry(entry)
    return data


def local_path(raw):
    # Publishing a project or updating an installation must never copy the learner's file.
    check(raw.is_absolute() and raw.suffix.lower() == ".json" and not raw.anchor.startswith("\\\\"))
    check(not any(p.is_symlink() or (hasattr(p, "is_junction") and p.is_junction())
                  for p in (raw, *raw.parents)))
    if os.name == "nt":
        check(":" not in str(raw)[len(raw.drive):])
    path = raw.resolve()
    check(path.parent.is_dir() and not path.is_relative_to(SKILL))
    check(not any((p / ".git").exists() or (p / "SKILL.md").is_file() for p in path.parents))
    if path.exists():
        info = path.stat()
        check(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and info.st_size <= MAX_SIZE)
    return path


def load(path):
    if not path.exists():
        return None
    return validate(read_json(path))


def revise(current, change):
    check(isinstance(change, dict))
    action = change.get("action")
    baseline = current or {"format": FORMAT, "revision": 0, "enabled": True, "entries": {}}
    entries = baseline["entries"].copy()
    enabled = baseline["enabled"]
    if action == "put":
        check(set(change) == {"action", "id", "entry"})
        key = identifier(change["id"])
        entry = validate_entry(change["entry"])
        check(entry != entries.get(key))
        entries[key] = entry
    elif action == "remove":
        check(set(change) == {"action", "id"})
        del entries[identifier(change["id"])]
    else:
        check(current is not None and set(change) == {"action"})
        if action == "delete":
            return None
        check(action in ("enable", "disable") and enabled != (action == "enable"))
        enabled = action == "enable"
    return validate({**baseline, "revision": baseline["revision"] + 1, "enabled": enabled, "entries": entries})


def serialize(state):
    content = (json.dumps(state, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    check(len(content) <= MAX_SIZE)
    return content


def preview(path, current, change):
    updated = revise(current, change)
    if updated is not None:
        serialize(updated)
    # Bind approval to the exact path, previous contents and proposed state. Never print unrelated entries.
    bound = json.dumps([str(path), current, updated], ensure_ascii=False, sort_keys=True, allow_nan=False)
    result = {"action": change["action"], "from_revision": current["revision"] if current else 0,
              "to_revision": updated["revision"] if updated else None,
              "approval": hashlib.sha256(bound.encode("utf-8")).hexdigest()}
    if "id" in change:
        key = change["id"]
        result.update(id=key, before=current["entries"].get(key) if current else None,
                      after=updated["entries"].get(key))
    else:
        result["entry_count"] = len(current["entries"])
    return updated, result


@contextmanager
def exclusive(path):
    lock = path.with_suffix(".json.lock")
    try:
        with lock.open("x", encoding="ascii"):
            pass
    except FileExistsError:
        raise ValueError("Learning file is busy") from None
    try:
        yield
    finally:
        lock.unlink(missing_ok=True)


def commit(path, change, approval):
    with exclusive(path):
        current = load(local_path(path))
        state, proposal = preview(path, current, change)
        if proposal["approval"] != approval:
            raise ValueError("Review the exact change against the latest file")
        if state is None:
            if load(local_path(path)) != current:
                raise ValueError("Learning file changed")
            path.unlink()
            return {"status": "deleted"}
        content = serialize(state)
        handle = tempfile.NamedTemporaryFile(dir=path.parent, delete=False)
        temporary = Path(handle.name)
        try:
            with handle as out:
                out.write(content)
                out.flush()
                os.fsync(out.fileno())
            if load(local_path(path)) != current:
                raise ValueError("Learning file changed")
            os.replace(temporary, path)
        finally:
            temporary.unlink(missing_ok=True)
        return {"status": "saved", "revision": state["revision"], "enabled": state["enabled"]}


def select(profile, language, genre, subject):
    if not profile or not profile["enabled"]:
        return {"status": "inactive", "entries": {}}
    scope = {"language": language, "genre": genre, "subject": subject}
    matches = {}
    for key, entry in profile["entries"].items():
        if all(entry[name].casefold() in ("*", value.casefold()) for name, value in scope.items()):
            matches[key] = entry
    return {"status": "active", "revision": profile["revision"], "entries": matches}


def progress(profile, language, genre, subject):
    """Group observations by goal, without turning attempts into a grade or inferring mastery."""
    active = select(profile, language, genre, subject)
    if active["status"] != "active":
        return {"status": "inactive", "goals": []}
    goals = {}
    for key, entry in active["entries"].items():
        if entry["kind"] == "practice":
            goals.setdefault(entry["goal"], []).append({"id": key, **entry})
    rows = []
    for goal, observations in goals.items():
        dates = sorted({row["date"] for row in observations})
        independent = {row["date"] for row in observations if row["outcome"] == "independent"}
        recent = [{k: row[k] for k in ("id", "outcome", "note", "next")}
                  for row in observations if row["date"] == dates[-1]]
        rows.append({"goal": goal, "days": len(dates), "days_with_independent_attempt": len(independent),
                     "latest_date": dates[-1], "latest_observations": recent})
    return {"status": "active", "revision": active["revision"],
            "goals": sorted(rows, key=lambda row: row["latest_date"], reverse=True)}


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("command", choices=("show", "select", "progress", "preview", "apply"))
    parser.add_argument("path", type=Path, help="Absolute path to a dedicated private JSON file outside Git")
    parser.add_argument("--approval", help="Token from the approved preview, required for apply")
    for field in ("language", "genre", "subject"):
        parser.add_argument("--" + field)
    args = parser.parse_args()
    scope = [args.language, args.genre, args.subject]
    if (args.command == "apply") != bool(args.approval):
        parser.error("Use --approval only with apply. Preview the change first.")
    scoped = args.command in ("select", "progress")
    if (scoped and not all(scope)) or (not scoped and any(scope)):
        parser.error("Select and progress require all three scope options")
    try:
        path = local_path(args.path)
        if args.command == "show":
            result = load(path) or {"status": "absent"}
        elif scoped:
            result = (progress if args.command == "progress" else select)(load(path), *scope)
        else:
            raw = sys.stdin.buffer.read(MAX_SIZE + 1)
            check(len(raw) <= MAX_SIZE)
            change = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=distinct_fields,
                                parse_constant=invalid_constant)
            if args.command == "preview":
                _, result = preview(path, load(path), change)
            else:
                result = commit(path, change, args.approval)
        print(json.dumps(result, ensure_ascii=True, indent=2))
    except (ValueError, TypeError, KeyError, OSError, RecursionError, OverflowError):
        parser.exit(2, "Check the private path, file, change and approval. Preview again after any edit.\n")


if __name__ == "__main__":
    main()
