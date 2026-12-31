"""Add a planned, explicitly authorized live or replayed scholarly search to a new ledger."""
import argparse
import json
import os
from pathlib import Path
import sys

from forskningsdata import read_json, record
import scholarly_fetch as transport
from scholarly_index import prepare
from scholarly_ledger import base_ledger, integrate, version_groups

CACHE_LIMIT = 16 * 1024 * 1024


def save(path, data):
    content = (json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8")
    with path.open("xb") as target:
        target.write(content)


def execute(plan, ledger, output, *, live=False, replay=None, cache=None):
    if live is not True and live is not False or (live and replay is not None) or (cache is not None and not live):
        raise ValueError("Choose a plan, --live with optional --cache, or offline --replay")
    destinations = [output] if cache is None else [output, cache]
    if (len({p.resolve() for p in destinations}) != len(destinations)
            or any(os.path.lexists(p) or not p.parent.is_dir() for p in destinations)):
        raise ValueError("Choose distinct, new files in existing local directories")
    request = prepare(read_json(plan))
    data = record(read_json(ledger), "Ledger")
    base_ledger(data, request)
    if replay is not None:
        if not replay.is_file() or replay.stat().st_size > CACHE_LIMIT:
            raise ValueError("Expected a local cache of at most 16 MiB")
        result = transport.replay(request, read_json(replay))
    else:
        result = transport.collect(request, live=live)
    updated = integrate(data, result, replay=replay is not None)
    if cache is not None:
        save(cache, transport.snapshot(result))
    save(output, updated)
    row = updated["searches"][-1]
    return {"status": row["status"], "stop": result["stop"], "replay": replay is not None,
            "pages": len(result["pages"]), "leads": len(row.get("found", [])),
            "version_groups_to_check": len(version_groups(updated["sources"]))}


def replay_series(source, ledger, output):
    """Replay up to twenty local snapshots in order. This path has no network branch."""
    if (os.path.lexists(output) or not output.parent.is_dir() or not source.is_file()
            or source.stat().st_size > CACHE_LIMIT):
        raise ValueError("Check local trial inputs and the new destination")
    receipts = read_json(source)
    if not isinstance(receipts, list) or not 1 <= len(receipts) <= 20:
        raise ValueError("Expected one to twenty local snapshots")
    log = record(read_json(ledger), "Ledger")
    original = len(log.get("sources", []))
    returned = 0
    for entry in receipts:
        result = transport.replay(entry["result"]["request"], entry)
        log = integrate(log, result, replay=True)
        returned += sum(page["returned"] for page in result["pages"])
    save(output, log)
    return {"status": "replayed", "runs": len(receipts), "returned": returned,
            "added": len(log["sources"]) - original, "replay": True}


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("request", type=Path, help="Public-only request JSON, distinct from the ledger")
    parser.add_argument("--ledger", required=True, type=Path, help="Read this existing local ledger")
    parser.add_argument("--output", required=True, type=Path, help="Create a new local ledger")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--live", action="store_true",
                      help="Send only the approved public query or MED identifier to the chosen index")
    mode.add_argument("--replay", type=Path, help="Read this saved result with no network fallback")
    parser.add_argument("--cache", type=Path, help="Save a new local snapshot of this live request")
    mode.add_argument("--replay-series", action="store_true", help="Read the request file as a local snapshot list")
    args = parser.parse_args()
    if args.replay_series and args.cache:
        parser.error("--cache is for live searches only")
    try:
        if args.replay_series:
            summary = replay_series(args.request, args.ledger, args.output)
        else:
            summary = execute(args.request, args.ledger, args.output,
                              live=args.live, replay=args.replay, cache=args.cache)
    except (OSError, TypeError, ValueError, KeyError, AttributeError, RecursionError, OverflowError) as exc:
        # Underlying exceptions may contain private paths, JSON labels or query fragments.
        parser.error("Check the request, ledger, cache and new output paths. " + type(exc).__name__)
    print(json.dumps(summary, sort_keys=True))
    if not args.replay_series and summary["stop"] not in ("planned", "reported_total", "page_limit"):
        sys.exit(1)


if __name__ == "__main__":
    main()
