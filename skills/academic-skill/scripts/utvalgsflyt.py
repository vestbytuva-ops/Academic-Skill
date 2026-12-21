"""Reconcile the stages of a selection audit before presenting counts."""

STAGES = (
    ("identified", ("unexported",)),
    ("exported", ("duplicates", "pending_screen")),
    ("screened", ("excluded_screen",)),
    ("reports_sought", ("pending_retrieval", "not_retrieved", "pending_full_text")),
    ("reports_assessed", ("excluded_full_text",)),
    ("included_reports", ()),
)
OPEN = ("unexported", "pending_screen", "pending_retrieval", "pending_full_text")


def reconcile(report):
    """Recheck each transition and the reasons and links behind the final counts."""
    counts = dict(report["flow"])
    for stage, outcomes in STAGES:
        for key in (stage, *outcomes, "included_studies"):
            if key == "unexported":
                continue
            if type(counts.get(key)) is not int or counts[key] < 0:
                raise ValueError(f"Missing or invalid count for {key}")
    searches = report["searches"].values()
    gaps = [search["hits"] - search["exported"] for search in searches]
    if any(gap < 0 for gap in gaps) or sum(row["hits"] for row in searches) != counts["identified"]:
        raise ValueError("Search totals disagree with identified records")
    counts["unexported"] = sum(gaps)
    for (stage, outcomes), (next_stage, _) in zip(STAGES[:-1], STAGES[1:], strict=True):
        if counts[stage] != counts[next_stage] + sum(counts[name] for name in outcomes):
            raise ValueError(f"Selection counts do not reconcile at {stage}")
    if sum(report["full_text_reasons"].values()) != counts["excluded_full_text"]:
        raise ValueError("Full-text reasons disagree with the number of exclusions")
    studies = report["reports_by_study"]
    reports = {key for linked in studies.values() for key in linked}
    if len(studies) != counts["included_studies"] or len(reports) != counts["included_reports"]:
        raise ValueError("Study links disagree with the included reports or studies")
    return counts


def is_open(counts):
    return any(counts[key] for key in OPEN)

LANGUAGES = ("nb", "nn", "en")
LABELS = {
    "title": ("Fra søketreff til studier", "Frå søkjetreff til studiar", "From search results to studies"),
    "open": ("Foreløpige tall", "Førebelse tal", "Provisional counts"),
    "closed": ("Alle treff er gjort rede for", "Alle treff er gjorde greie for", "All records accounted for"),
    "identified": ("Treff i søkene", "Treff i søka", "Records identified"),
    "unexported": ("Mangler i eksporten", "Manglar i eksporten", "Missing from exports"),
    "exported": ("Eksporterte treff", "Eksporterte treff", "Records exported"),
    "duplicates": ("Dubletter", "Dublettar", "Duplicates removed"),
    "pending_screen": ("Til første vurdering", "Til første vurdering", "Awaiting screening"),
    "screened": ("Vurderte treff", "Vurderte treff", "Records screened"),
    "excluded_screen": ("Utelatt ved første vurdering", "Utelatne ved første vurdering", "Excluded at screening"),
    "reports_sought": ("Rapporter søkt i fulltekst", "Rapportar søkte i fulltekst", "Reports sought for retrieval"),
    "pending_retrieval": ("Venter på fulltekst", "Ventar på fulltekst", "Awaiting retrieval"),
    "not_retrieved": ("Ikke hentet", "Ikkje henta", "Not retrieved"),
    "pending_full_text": ("Uleste eller uavklarte fulltekster", "Ulesne eller uavklarte fulltekstar",
                          "Awaiting full-text decision"),
    "reports_assessed": ("Fulltekster vurdert", "Fulltekstar vurderte", "Reports assessed in full"),
    "excluded_full_text": ("Utelatt etter fulltekstlesing", "Utelatne etter fulltekstlesing", "Excluded after full review"),
    "included_reports": ("Inkluderte rapporter", "Inkluderte rapportar", "Included reports"),
    "included_studies": ("Ulike studier", "Ulike studiar", "Distinct studies"),
    "note": ("Flere rapporter kan gjelde samme studie. En rapport kan beskrive flere studier.",
             "Fleire rapportar kan gjelde same studie. Ein rapport kan omtale fleire studiar.",
             "Several reports can describe one study. A report can cover several studies."),
}


def labels(language):
    index = LANGUAGES.index(language)
    return {key: words[index] for key, words in LABELS.items()}


def summary(counts, language):
    words = labels(language)
    lines = [words["title"], words["open" if is_open(counts) else "closed"], ""]
    for stage, outcomes in STAGES:
        lines.append(f"{words[stage]} · {counts[stage]}")
        lines.extend(f"  {words[key]} · {counts[key]}" for key in outcomes if counts[key])
    lines.extend((f"{words['included_studies']} · {counts['included_studies']}", "", words["note"]))
    return "\n".join(lines)
