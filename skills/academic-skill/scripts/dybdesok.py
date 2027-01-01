"""Find evidence gaps and plan another pass over an existing research ledger, offline."""

import argparse
from collections import defaultdict
import json
import math
from pathlib import Path

from forskningsdata import entries, read_json, record, text, unique_id
from sjekk_forskningslogg import READABLE, comparison_title, report
from sokeplan import words
from sokespor import DIMENSIONS, identifiers


# Search prompts are hints for an agent with authorized tools. Some tasks need
# re-reading or a private check, so they deliberately have no search template.
PRIORITIES = (
    "check_direction", "check_claim", "reconcile", "review_coverage", "review_challenge", "check_passage", "check_identity", "outside_selection", "missing_route",
    "check_access",
    "follow_lead", "trace_primary", "discover", "align_basis", "check_origins", "challenge", "revise_claim",
)
PROBES = {
    "reconcile": (("status", "correction", "rettelse"), ("trace", "supplementary results", "tilleggsresultater")),
    "check_access": (("trace", "open access manuscript", "åpent arkiv fulltekst"),),
    "trace_primary": (("trace", "original study data", "originalstudie data"),),
    "discover": (("discover", "", ""),),
    "align_basis": (("trace", "methods outcome definition", "metode utfallsmål"),),
    "check_origins": (("trace", "included studies dataset", "inkluderte studier datasett"),),
    "challenge": (("challenge", "replication", "replikasjon"), ("challenge", "no effect", "ingen effekt")),
}


def agenda(findings, comparisons):
    """Prioritize discrepancies and gaps before drafting more queries."""
    tasks = defaultdict(list)
    for item in findings:
        for action in item["actions"]:
            tasks[action].append(item["claim"])
    for comparison in comparisons:
        if comparison["status"] == "review_basis":
            for key in (comparison["left"], comparison["right"]):
                if key not in tasks["align_basis"]:
                    tasks["align_basis"].append(key)
    return [{"action": name, "targets": tasks[name]} for name in PRIORITIES if tasks[name]]


def public_terms(item, key):
    terms = words(item, "public_terms", key)
    if any("://" in term or "@" in term or "=" in term for term in terms):
        raise ValueError(f"{key}: keep links and account details out of public_terms")
    return " ".join(terms)


def search_topics(task, claims, sources, findings):
    """Resolve a source-level gap to the affected reference, never to a neighbouring study."""
    action = task["action"]
    for target in task["targets"]:
        claim = claims[target]
        if action in ("check_access", "check_origins"):
            for index in findings[target]["checks"][action]:
                key = claim["evidence"][index - 1]["source"].strip()
                yield target, public_terms(sources[key], key)
        else:
            yield target, public_terms(claim, target)


def drafts(claims, sources, searches, findings, tasks, rounds, language):
    """Use explicitly provided public vocabulary only. Never reuse a private claim as a query."""
    if language not in ("en", "nb"):
        raise ValueError("Choose en or nb for follow-up queries")
    known = {" ".join(row["query"].split()).casefold() for row in searches.values()}
    planned = {}
    serial = 0
    number = rounds[-1]["round"] + 1 if rounds else 1
    for task in tasks:
        for purpose, en, nb in PROBES.get(task["action"], ()):
            for target, topic in search_topics(task, claims, sources, findings):
                if not topic:
                    continue
                query = f"{topic} {en if language == 'en' else nb}".strip()
                normalized = query.casefold()
                if normalized in known:
                    continue
                if normalized not in planned:
                    serial += 1
                    while f"Next{serial}" in searches:
                        serial += 1
                    planned[normalized] = {"id": f"Next{serial}", "platform": "Web search",
                                           "purpose": purpose, "query": query, "status": "planned",
                                           "round": number, "targets": []}
                if target not in planned[normalized]["targets"]:
                    planned[normalized]["targets"].append(target)
    return list(planned.values())


def indexed(log, key):
    """Use IDs validated by the ordinary ledger checker."""
    return {row["id"].strip(): row for row in log.get(key, [])}


def trail(searches, sources, claims):
    """Separate search effort from material found and from the origins it reports."""
    seen = {key for key, source in sources.items() if source.get("supplied")}
    origins = {item for key in seen for item in sources[key].get("origins", [])}
    rounds, targeted = {}, defaultdict(list)
    last_round = 0
    last_date = ""
    for key, search in searches.items():
        targets = identifiers(search, "targets", key)
        if set(targets) - claims.keys():
            raise ValueError(f"{key}: unknown target claim")
        for target in targets:
            targeted[target].append(key)
        number = search.get("round", 1)
        if type(number) is not int or number < 1:
            raise ValueError(f"{key}: expected a positive round number")
        if search["status"].strip() == "planned":
            continue
        date = search["date"].strip()
        if number < last_round or date < last_date:
            raise ValueError(f"{key}: put attempts in chronological round order")
        last_round, last_date = number, date
        step = rounds.setdefault(number, {
            "round": number, "run": [], "blocked": [], "new_sources": [], "new_origins": [],
            "unmapped": [], "repeated_sources": [], "empty": [],
        })
        if search["status"].strip() == "blocked":
            step["blocked"].append(key)
            continue
        step["run"].append(key)
        if not search["found"] and not search.get("hits"):
            step["empty"].append(key)
        for source in search["found"]:
            if source in seen:
                if source not in step["repeated_sources"]:
                    step["repeated_sources"].append(source)
                continue
            seen.add(source)
            step["new_sources"].append(source)
            row = sources[source]
            if not row.get("origins") or row.get("partial_origins"):
                step["unmapped"].append(source)
            for origin in row.get("origins", []):
                if origin not in origins:
                    step["new_origins"].append(origin)
                    origins.add(origin)
    return list(rounds.values()), targeted, seen


def screening_checks(selection, sources):
    """Reuse the validated screening log, checking both ID and normalized title."""
    if selection is None:
        return {}
    included = {row["id"].strip(): row for row in selection["records"] if row["status"].strip() == "included"}
    issues = {}
    for key, source in sources.items():
        if key not in included:
            issues[key] = "outside_selection"
        elif comparison_title(included[key], key) != comparison_title(source, key):
            issues[key] = "check_identity"
    return issues


def passage_needs_review(item, source, match, coverage):
    """A matching text fragment alone cannot establish the timing and speaker."""
    if match is not None and match != "exact":
        return True
    if "region" in item or coverage.get("visual_review"):
        return match != "exact" or not coverage.get("visual_review") or not item.get("region")
    if "track" in source or "start" in item or "cues" in coverage:
        return (match != "exact" or "start" not in item or coverage.get("track") != "manual"
                or not source.get("track_language") or bool(coverage.get("overlapping_cues")))
    return False


def challenge_record(claim, attempts):
    """Connect contrary searches to actual evidence decisions for just this claim."""
    runs = {key: row["found"] for key, row in attempts.items()
            if row["purpose"].strip() == "challenge" and row["status"].strip() == "run"}
    candidates = {source for found in runs.values() for source in found}
    recorded = {item["source"].strip() for item in claim.get("evidence", [])}
    excluded = set()
    key = claim["id"].strip()
    for raw in entries(claim, "set_aside", key):
        item = record(raw, key)
        source = text(item, "source", key)
        text(item, "reason", key)
        if source not in candidates or source in recorded or source in excluded:
            raise ValueError(f"{key}: set aside only distinct challenge hits outside this claim's evidence")
        excluded.add(source)
    return {
        "challenges_run": list(runs),
        "empty_challenges": [name for name, hits in runs.items() if not hits and not attempts[name].get("hits")],
        "in_evidence": sorted(candidates & recorded),
        "set_aside": sorted(excluded),
        "unassessed": sorted(candidates - recorded - excluded),
    }


def direction_checks(claim, sources, direct):
    """Check only the sign of matched, unadjusted differences. Never change an estimate."""
    results = {}
    evidence = claim.get("evidence", [])
    for raw in entries(claim, "directions", claim["id"]):
        row = record(raw, "Direction")
        key = unique_id(row, results, "Direction")
        refs = [row.get(field) for field in ("means_at", "estimate_at")]
        if any(type(i) is not int or not 1 <= i <= len(evidence) for i in refs):
            raise ValueError(f"{key}: supply one-based evidence positions for both means and estimate")
        metric = text(row, "metric", key)
        if metric not in ("mean_difference", "standardized_mean_difference"):
            raise ValueError(f"{key}: expected an unadjusted mean difference or its standardized form")
        means = record(row.get("means"), key)
        group = text(row, "positive_for", key)
        labels = {" ".join(name.split()).casefold() for name in means if isinstance(name, str)}
        if len(means) != 2 or len(labels) != 2 or "" in labels or group not in means:
            raise ValueError(f"{key}: name two distinct groups and the group higher for a positive effect")
        estimate = row.get("estimate")
        for value in [*means.values(), estimate]:
            if type(value) is not int and (type(value) is not float or not math.isfinite(value)):
                raise ValueError(f"{key}: expected finite numbers")
        other = next(name for name in means if name != group)
        origin = text(row, "origin", key)
        items = [evidence[i - 1] for i in refs]
        shared = all(origin in sources[item["source"].strip()].get("origins", []) for item in items)
        left, right = (item.get("basis", {}) for item in items)
        required = [dim for dim in DIMENSIONS if dim != "unit" or metric == "mean_difference"]
        matched = ("unit" in left and "unit" in right
                   and all(dim in left and dim in right and left[dim].strip() == right[dim].strip()
                           for dim in required))
        if not all(i in direct for i in refs):
            status = "unresolved"
        elif not shared or not matched:
            status = "review_basis"
        elif means[group] == means[other] or estimate == 0:
            status = "check_zero"
        elif (means[group] > means[other]) != (estimate > 0):
            status = "opposite"
        else:
            status = "same"
        results[key] = {"id": key, "means_at": refs[0], "estimate_at": refs[1], "status": status}
    return list(results.values())


def assess(claim, sources, seen, attempts, matches, screening, coverage):
    """Classify reported evidence, without treating a negative result as proof of absence."""
    positions = {label: [] for label in ("supports", "contradicts", "limits")}
    by_origin = defaultdict(list)
    unresolved = []
    has_context = False
    reasons = defaultdict(list)
    direct = []
    for i, item in enumerate(claim.get("evidence", []), 1):
        key = item["source"].strip()
        src = sources[key]
        label = item["assessment"].strip()
        problems = []
        if key not in seen:
            problems.append("missing_route")
        if key in screening:
            problems.append(screening[key])
        if src["access"].strip() not in READABLE:
            problems.append("check_access")
        if src["role"].strip() == "lead" or label == "pending":
            problems.append("follow_lead")
        if passage_needs_review(item, src, matches.get(i), coverage.get(key, {})):
            problems.append("check_passage")
        if problems:
            for problem in problems:
                reasons[problem].append(i)
            unresolved.append(i)
            continue
        positions[label].append(i)
        has_context = True
        if src["role"].strip() in ("primary", "synthesis") and label != "limits":
            direct.append(i)
        if not src.get("origins") or src.get("partial_origins"):
            reasons["check_origins"].append(i)
        for origin in src.get("origins", []):
            if key not in by_origin[origin]:
                by_origin[origin].append(key)

    challenges = challenge_record(claim, attempts)
    if positions["supports"] and positions["contradicts"]:
        state = "conflict"
    elif positions["contradicts"]:
        state = "counterevidence"
    elif positions["supports"]:
        state = "reported_support"
    elif positions["limits"]:
        state = "limits_only"
    else:
        state = "unresolved"

    directions = direction_checks(claim, sources, direct)
    actions = []
    if any(row["status"] != "same" for row in directions):
        actions.append("check_direction")
    if state == "conflict":
        actions.append("reconcile")
    actions.extend(reasons)
    if not direct:
        actions.append("trace_primary" if has_context or unresolved else "discover")
    limited = [key for key, row in attempts.items() if row["status"] == "run" and "retrieval" in row
               and (row["retrieval"]["stop"] != "reported_total" or row["retrieval"]["unidentified"]
                    or row["retrieval"]["conflicts"])]
    if limited:
        actions.append("review_coverage")
        challenges["limited_searches"] = limited
    if challenges["unassessed"]:
        actions.append("review_challenge")
    elif not challenges["in_evidence"]:
        actions.append("challenge")
    if state == "counterevidence":
        actions.append("revise_claim")
    return {
        "claim": claim["id"].strip(), "state": state, "evidence": positions, "unresolved": unresolved,
        "direct": direct, "checks": dict(reasons), "directions": directions, **challenges,
        "blocked": [k for k, row in attempts.items() if row["status"].strip() == "blocked"],
        "planned": [k for k, row in attempts.items() if row["status"].strip() == "planned"],
        "shared_origins": {origin: keys for origin, keys in by_origin.items() if len(keys) > 1},
        "actions": actions,
    }


def compare(data, claims, findings, sources):
    """Compare both sides on the requested dimensions without awarding a winner."""
    comparisons = {}
    for raw in entries(data, "comparisons", "Ledger"):
        row = record(raw, "Comparison")
        key = unique_id(row, comparisons, "Comparison")
        sides = [text(row, side, key) for side in ("left", "right")]
        if len(set(sides)) != 2 or set(sides) - claims.keys():
            raise ValueError(f"{key}: choose two distinct existing claims")
        dimensions = identifiers(row, "dimensions", key)
        if not dimensions or set(dimensions) - set(DIMENSIONS):
            raise ValueError(f"{key}: supply comparison dimensions from {', '.join(DIMENSIONS)}")

        absent, different, missing = [], [], {}
        evidence, origins, cited = {}, {}, {}
        for side in sides:
            positions = findings[side]["direct"]
            if not positions:
                absent.append(side)
            evidence[side] = [claims[side]["evidence"][pos - 1] for pos in positions]
            cited[side] = {item["source"].strip() for item in evidence[side]}
            origins[side] = {unit for src in cited[side] for unit in sources[src].get("origins", [])}
        for dim in dimensions:
            labels = set()
            for side in sides:
                for item in evidence[side]:
                    basis = item.get("basis", {})
                    if dim in basis:
                        labels.add(basis[dim].strip())
                    elif dim not in missing.setdefault(side, []):
                        missing[side].append(dim)
            if len(labels) > 1:
                different.append(dim)
        left, right = sides
        comparisons[key] = {
            "id": key, "left": left, "right": right, "missing_side": absent,
            "missing_basis": missing, "different_basis": different,
            "shared_sources": sorted(cited[left] & cited[right]),
            "shared_origins": sorted(origins[left] & origins[right]),
            "conflicts": [side for side in sides if findings[side]["state"] == "conflict"],
            "check_claims": [side for side in sides if findings[side].get("claim_checks")],
            "status": "one_sided" if absent else "review_basis" if missing or different else "labels_match",
        }
    return list(comparisons.values())


def changes(previous, current, current_findings):
    """Compare local snapshots without losing past attempts or exposing research text."""
    old_findings = {row["claim"]: row for row in investigate(previous, historical=True)["claims"]}
    if text(previous, "question", "Previous") != text(current, "question", "Ledger"):
        raise ValueError("Use the same research question when resuming")
    old = {key: indexed(previous, key) for key in ("sources", "claims", "searches", "comparisons")}
    new = {key: indexed(current, key) for key in old}
    for group, rows in old.items():
        if rows.keys() - new[group].keys():
            raise ValueError(f"Keep previous {group} when resuming")

    for name, fields in (("sources", ("title", "locator", "doi")), ("claims", ("text",)),
                         ("comparisons", ("left", "right", "dimensions"))):
        for key, row in old[name].items():
            if any(row.get(field) != new[name][key].get(field) for field in fields):
                raise ValueError(f"{key}: use a new ID for a different source, claim or comparison")

    def attempts(rows):
        return [(key, row) for key, row in rows.items() if row["status"].strip() != "planned"]

    past = attempts(old["searches"])
    now = attempts(new["searches"])
    if past != now[:len(past)]:
        raise ValueError("Append new attempts and preserve earlier runs and blocks in order")
    for key, row in old["searches"].items():
        if row["status"].strip() == "planned":
            fields = ("platform", "query", "purpose", "seed", "targets")
            if any(row.get(f) != new["searches"][key].get(f) for f in fields):
                raise ValueError(f"{key}: use a new ID for a different planned search")

    def traced(snapshot):
        supplied = {key for key, row in snapshot["sources"].items() if row.get("supplied")}
        return supplied | {key for row in snapshot["searches"].values() for key in row.get("found", [])}

    # An existing, previously untraceable source can acquire its first route
    # without any edit to the source record or the claims that use it.
    newly_traced = (traced(new) - traced(old)) & old["sources"].keys()
    changed_sources = {key for key, row in old["sources"].items() if row != new["sources"][key]}
    revisit = changed_sources | newly_traced
    affected = []
    for key, row in old["claims"].items():
        revised = new["claims"][key]
        new_gap = old_findings[key]["unassessed"] != current_findings[key]["unassessed"]
        if row != revised or new_gap or any(e["source"].strip() in revisit for e in revised.get("evidence", [])):
            affected.append(key)
    dependent = [key for key, row in old["comparisons"].items()
                 if row["left"].strip() in affected or row["right"].strip() in affected]
    return {
        "added": {name: [key for key in rows if key not in old[name]] for name, rows in new.items()},
        "new_runs": [key for key, row in now[len(past):] if row["status"].strip() == "run"],
        "new_blocks": [key for key, row in now[len(past):] if row["status"].strip() == "blocked"],
        "revised_sources": sorted(changed_sources), "newly_traced": sorted(newly_traced),
        "recheck_claims": affected, "recheck_comparisons": dependent,
    }


def investigate(data, *, bindings=(), selection=None, previous=None, queries=None, historical=False):
    """Read only explicitly bound files and expose references by ID and evidence position."""
    checked = report(data, selection, bindings=bindings, historical=historical)
    if "search_trace" not in checked:
        raise ValueError("Use a search ledger with searches and source roles. Mark supplied material explicitly.")
    sources, claims, searches = (indexed(data, name) for name in ("sources", "claims", "searches"))
    rounds, targeted, seen = trail(searches, sources, claims)
    screening = screening_checks(selection, sources)
    matches = defaultdict(dict)
    for match in checked["matches"]:
        matches[match["claim"]][match["evidence"]] = match["status"]
    findings = []
    for key, claim in claims.items():
        attempts = {s: searches[s] for s in targeted[key]}
        finding = assess(claim, sources, seen, attempts, matches[key], screening, checked["coverage"])
        if key in checked["claim_checks"]:
            finding["claim_checks"] = checked["claim_checks"][key]
            finding["actions"].insert(0, "check_claim")
        findings.append(finding)

    by_claim = {row["claim"]: row for row in findings}
    comparisons = compare(data, claims, by_claim, sources)
    tasks = agenda(findings, comparisons)
    result = {
        "scope": checked["scope"], "ledger_review_count": len(checked["review"]),
        "searches": checked["search_trace"]["status"], "rounds": rounds, "claims": findings,
        "comparisons": comparisons, "next": tasks,
    }
    if previous is not None:
        result["changes"] = changes(previous, data, by_claim)
    if queries is not None:
        result["drafts"] = drafts(claims, sources, searches, by_claim, tasks, rounds, queries)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ledger", type=Path)
    parser.add_argument("--queries", choices=("nb", "en"), help="Draft offline searches from public_terms only")
    parser.add_argument("--previous", type=Path, help="Compare a prior local snapshot of this ledger")
    parser.add_argument("--selection", type=Path, help="Use the literature selection log")
    parser.add_argument("--source", nargs=2, action="append", default=[], metavar=("ID", "FILE"),
                        help="Check passages against local files as in sjekk_forskningslogg.py")
    args = parser.parse_args()
    try:
        selection = read_json(args.selection) if args.selection else None
        previous = read_json(args.previous) if args.previous else None
        result = investigate(read_json(args.ledger), bindings=args.source, selection=selection,
                             previous=previous, queries=args.queries)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
