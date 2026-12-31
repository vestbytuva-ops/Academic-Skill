"""Compute a local snapshot from an explicit record. No grading, storage or system clock."""
import csv
from datetime import date, timedelta
import hashlib
from io import StringIO
import json
import unicodedata

from forskningsdata import entries, record


def json_bytes(data):
    return (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def empty_history(plan):
    # Bind observations to the exact plan, including its criteria, solutions and evidence.
    canonical = json.dumps(plan, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return {"format": "academic-attempts/1", "pack": plan["id"],
            "revision": hashlib.sha256(canonical.encode("utf-8")).hexdigest(), "attempts": []}


def day(value):
    parsed = date.fromisoformat(value)
    if parsed.isoformat() != value:
        raise ValueError("Use a calendar date in YYYY-MM-DD form")
    return parsed


def observation_text(value):
    if (not isinstance(value, str) or not value.strip() or len(value) > 500
            or any(unicodedata.category(c) in ("Cc", "Cs") and c not in "\t\n\r" for c in value)):
        raise ValueError("Write a brief observation and a specific next check")
    return " ".join(value.split())


def csv_bytes(headers, rows):
    stream = StringIO(newline="")
    writer = csv.writer(stream, quoting=csv.QUOTE_ALL, lineterminator="\n")
    writer.writerow(headers)
    writer.writerows(rows)
    return stream.getvalue().encode("utf-8")


def read_attempts(plan, history, today):
    expected = empty_history(plan)
    attempts = entries(record(history, "Attempt log"), "attempts", "Attempt log")
    if "attempts" not in history or {**history, "attempts": []} != expected:
        raise ValueError("Use the matching template or recheck the edited plan before carrying attempts forward")
    items = {row["id"]: row for row in plan["items"] if row["status"] == "checked"}
    previous, seen = date.min, set()
    for attempt in attempts:
        row = record(attempt, "Observation")
        required = {"date", "item", "mode", "outcome"}
        if row.get("outcome") != "correct":
            required |= {"observation", "next_check"}
        if (set(row) != required or row["item"] not in items or row["mode"] not in ("independent", "helped")
                or row["outcome"] not in ("correct", "partial", "retry")):
            raise ValueError("Use only observed attempts on checked items")
        when = day(row["date"])
        signature = json.dumps(row, sort_keys=True, ensure_ascii=False)
        if not previous <= when <= today or signature in seen:
            raise ValueError("Use chronological observations without future dates or duplicate entries")
        previous = when
        seen.add(signature)
        if row["outcome"] != "correct":
            for key in ("observation", "next_check"):
                observation_text(row[key])
        yield row


def independent_days(records):
    """Count consecutive successful practice dates, never repeated successes on one day."""
    by_day = {}
    for row in records:
        success = row["mode"] == "independent" and row["outcome"] == "correct"
        by_day[row["date"]] = by_day.get(row["date"], True) and success
    streak = 0
    for success in by_day.values():
        streak = streak + 1 if success else 0
    return streak


def interval(last, streak, today):
    # A transparent scheduling suggestion, never an inference about the learner's ability.
    if not last:
        return today, "first_try"
    delta = (1, 1, 3, 7, 14)[min(streak, 4)]
    due = day(last["date"]) + timedelta(days=delta)
    return due, "due" if due <= today else "later"


def next_question(plan, history, as_of):
    """Recommend one question without disclosing solutions, hints or the learner's notes."""
    today = day(as_of)
    by_item = {item["id"]: [] for item in plan["items"]}
    for attempt in read_attempts(plan, history, today):
        by_item[attempt["item"]].append(attempt)
    by_goal = {goal["id"]: [] for goal in plan["objectives"]}
    for item in plan["items"]:
        if item["status"] == "checked":
            by_goal[item["objective"]].append(item)

    ready, choices, deferred = set(), [], []
    for goal in plan["objectives"]:
        items = by_goal[goal["id"]]
        if not items or not ready.issuperset(goal["requires"]):
            continue
        complete = True
        for item in items:
            records = by_item[item["id"]]
            last = records[-1] if records else None
            if not last:
                priority, reason = 2, "first_try"
            elif last["outcome"] != "correct":
                priority, reason = 0, "retry"
            elif last["mode"] == "helped":
                priority, reason = 1, "try_independently"
            else:
                due, status = interval(last, independent_days(records), today)
                if status == "later":
                    deferred.append(due)
                    continue
                priority, reason = 3, "spaced_review"
            if reason != "spaced_review":
                complete = False
            choices.append((priority, reason, item))
        if complete:
            ready.add(goal["id"])
    if choices:
        _, reason, item = min(choices, key=lambda row: row[0])
        return {"status": "ask", "reason": reason, "item": item["id"], "prompt": item["prompt"]}
    if any(items and key not in ready for key, items in by_goal.items()) or not ready:
        return {"status": "check_prerequisites"}
    return {"status": "pause", "suggested_date": min(deferred).isoformat()}


def review(plan, history, as_of, spaced=False):
    today = day(as_of)
    grouped = {item["id"]: [] for item in plan["items"]}
    errors = []
    for row in read_attempts(plan, history, today):
        grouped[row["item"]].append(row)
        if row["outcome"] != "correct":
            # The prefix keeps arbitrary user notes in text fields when opened in a spreadsheet.
            notes = [f'[{row["item"]}] ' + observation_text(row[k]) for k in ("observation", "next_check")]
            errors.append([row["date"], row["item"], row["mode"], row["outcome"], *notes])

    goals = {g["id"]: g for g in plan["objectives"]}
    rows, schedule = [], []
    for item in plan["items"]:
        key = item["id"]
        records = grouped[key]
        last = records[-1] if records else {}
        streak = independent_days(records)
        objective = item["objective"]
        requires = goals[objective]["requires"]
        state = "unresolved" if item["status"] == "unresolved" else last.get("mode", "unattempted")
        rows.append({"item": key, "objective": objective, "requires": requires, "attempts": len(records),
                     "last_date": last.get("date"), "state": state, "outcome": last.get("outcome"),
                     "consecutive_independent_success_days": streak})
        if spaced and state != "unresolved":
            due, action = interval(last, streak, today)
            schedule.append([due.isoformat(), action, key, objective, " ".join(requires)])

    snapshot = {"format": "academic-progress/1", "pack": plan["id"], "revision": history["revision"],
                "as_of": as_of, "items": rows}
    files = {"progress.json": json_bytes(snapshot),
             "errors.csv": csv_bytes(["date", "item", "mode", "outcome", "observation", "next_check"], errors)}
    if spaced:
        schedule.sort(key=lambda entry: entry[0])
        files["review.csv"] = csv_bytes(["suggested_date", "status", "item", "objective", "requires"], schedule)
    return files
