# Evidence matrix and synthesis

Use a matrix to compare studies, reconcile multiple reports of a cohort or identify a gap. Start with [study selection](litteraturutvalg.md) for screening and counts. For a single claim, use [source checks](kildekontroll.md).

## Build the comparison

1. Turn the question into a few columns. Record sample, design, outcome, comparator, time, estimate, uncertainty and limitations relevant to the conclusion. Give the report ID and location for each finding.
2. Group reports by study. Add subrows for separate outcomes, visits or versions. Document possible participant overlap and access limits such as an abstract alone. If overlap is unclear, explain how treating reports as independent could change the conclusion.
3. Distinguish a measured zero, an outcome never measured and an outcome absent from the excerpt. Preserve original values alongside conversions. Align scale direction, unit, denominator and follow-up period.
4. Write across studies. Explain agreements and conflicts in terms of methods, samples and measurements. Connect each limitation to the conclusion it affects. Counting statistically significant results gives no estimate of a combined effect.
5. Limit gaps to material actually reviewed. Name an observation that could resolve each gap. Pooling requires compatible effects, uncertainty estimates and a plan for dependent observations.

## Could nonresponse change the conclusion?

Two fictional reports cover one course. The table paraphrases the Norwegian excerpts in English.

| Study and source | Outcome | Result | Interpretation |
| --- | --- | --- | --- |
| kurs1 · [A1, Table 1](../assets/ordliste-A1.txt) | Reported glossary use in the previous week, first term | 9 of 14 (64.3%) | All original students answered. |
| kurs1 · [B3, Methods p. 4 and Table 2](../assets/ordliste-B3.txt) | Same question, second term | 5 of 8 (62.5%) | Six original students did not answer. Individual pairs are unavailable. |

**Did use fall?** The percentage among respondents was 1.8 percentage points lower. For the original class, the direction remains uncertain. If none of the six missing students used the glossary, 5 of 14 used it. If all six did, 11 of 14 used it. That gives a change from −28.6 to +14.3 percentage points. Four additional yes responses would match the original count and five would exceed it.

**Did the glossary improve learning?** Both reports measure self-reported use. To assess learning, look for an achievement measure and a credible comparison. To describe who changed use, request linked responses or a transition table.

## Check the counts

Use the [follow-up calculator](../scripts/follow_up.py) for a binary question with complete baseline data and a known subset of the same eligible cohort assessed again. Confirm that the outcome definition is stable and everyone missing could meaningfully answer either way. For replacement participants, changing eligibility, survey weights or independent samples, describe the relevant populations separately. For paired numeric scores, use [quantitative analysis](kvantitativ-analyse.md).

~~~sh
python scripts/follow_up.py --cohort 14 --baseline-yes 9 --respondents 8 --follow-up-yes 5
~~~

Without Python, add zero and then all missing responses to the follow-up yes count. Subtract the baseline count from each endpoint, divide by the original cohort size and multiply by 100. These are possible changes in percentage points under the stated assumptions. There is no confidence level attached. Use the exact counts to determine direction before rounding. A null threshold means that outcome is impossible. Zero means the condition already holds with zero additional yes responses.

## Trace the sources

When the [research ledger](forskningsarbeid.md) covers the whole selection, use report IDs as source IDs. Run the [ledger check](../scripts/sjekk_forskningslogg.py) against the [fictional claims](../assets/ordlistebelegg.json) and [selection](../assets/litteraturutvalg.json) from the skill directory.

~~~sh
python -X utf8 scripts/sjekk_forskningslogg.py assets/ordlistebelegg.json --selection assets/litteraturutvalg.json
~~~

Review reports outside the selection, missing or unused inclusions and open issues in both logs. Resolve inconsistent titles against the original edition. Sources outside the selection cannot support claims in this check. Omit `--selection` for a partial ledger or background sources. Read the passages yourself to judge support.
