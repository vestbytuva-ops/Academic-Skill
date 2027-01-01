# Quantitative analysis

Start with the question and the unit each row represents. For a before-and-after question, establish whether the user wants to describe everyone measured at each visit, people measured twice, or the entire enrolled group. Those answers can differ even in direction. Use [data reports](datarapporter.md) for Office tables and [figures](forskningsfigurer.md) for estimates with intervals.

## Check the data

- Define the target population, quantity, unit and direction of comparison, for example “after minus before in points”. Distinguish planned analyses from questions raised by the data.
- Count independent units. Responses from one person, pupils in a class and repeated measurements can be related. Verify keys, dates and joins before counting. Keep the originals intact.
- Use the codebook to distinguish missing values, zero, “unsure” and “inapplicable”. Show denominators and exclusions at each step. Compare missingness across groups and visits.
- Inspect units, distributions and unusual observations. Check suspected errors against the original. Explain exclusions and show whether they affect the conclusion. Use only necessary de-identified fields and check whether small groups could reveal identities.

## Choose a comparison

| Question | Start with | Check |
| --- | --- | --- |
| How many chose A? | Count and proportion with the denominator, plus nonresponses | Eligibility, multiple selections and survey weights |
| What is typical? | Show the distribution. Use the median and quartiles for a skewed distribution or the mean and standard deviation for a question about averages. | Outliers, scale type and floor or ceiling effects |
| How do two groups differ? | Describe both groups and estimate the difference in the original unit. | Independence, unequal spread, clustering, selection and confounding |
| How did the same people change? | Calculate each complete pair's change. Report the counts at each visit and the paired count. | Mismatches, attrition and the distribution of changes |
| How are two variables related? | Inspect a scatter plot or cross-tabulation. | Curvature, repeated observations, influential points and possible confounders |

Match the method to the design, measurement scale and question. Consider Welch’s t-test for two independent group means. For a paired t-test, examine the differences. Justify the approximation using sample size and distribution. A normality test alone cannot settle the choice. For multiple comparisons, explain which were planned and how you addressed chance findings.

## Can missing scores reverse the conclusion?

Use a known scale shared by both visits when every row represents an eligible participant with two meaningful potential measurements. Get the limits from the instrument or the user. Observed extremes alone cannot establish the scale. Check that people missing both visits still have rows. If the limits or roster are unknown, report the observed results and explain what is needed to assess the full group.

The [example CSV](../assets/maalinger.csv) has six fictional participants. Its headers mean ID (`enhet`), group (`gruppe`), before (`før`) and after (`etter`). Run the [local tool](../scripts/beskriv_data.py) from the skill directory with Python 3.10 or later. It reads the selected UTF-8 file and prints JSON.

~~~sh
python -X utf8 scripts/beskriv_data.py assets/maalinger.csv --delimiter semicolon --decimal , --columns før etter
python -X utf8 scripts/beskriv_data.py assets/maalinger.csv --delimiter semicolon --decimal , --id enhet --paired før etter --bounds 0 10
~~~

| Population | Calculation | Finding |
| --- | --- | --- |
| Respondents at each visit | Before 20/5, after 15/5 | The mean fell from 4 to 3. The five respondents differ between visits. |
| Four people measured twice | Changes of +1, 0, +2 and −1 | Mean change was +0.5 points. |
| All six, assuming a 0–10 scale | The person starting at 10 could change by −10 to 0. The person ending at 3 could change by −7 to +3. | Mean change could range from (2 − 10 − 7)/6 to (2 + 0 + 3)/6, or −2.50 to +0.83 points. |

A concise answer would be “The four participants we measured twice improved by half a point on average. With two scores missing, the six participants as a group could have improved or declined.”

For a manual check, hold observed scores fixed. To minimise change, use the highest allowed missing baseline and lowest allowed missing follow-up. Reverse the choices to maximise it. Include both extremes for a row missing both scores. Average each scenario over all eligible rows. The tool reports these limits under `pairs.all_rows_mean_change_bounds` alongside the observed `pairs.after_minus_before`. These bounds describe possible values under the scale assumptions. They carry no confidence level or probability. Omit `--bounds` for complete-pair summaries alone.

## CSV conventions

- The defaults are comma-separated fields and a decimal point. Use `--delimiter tab` for tabs. The decimal mark also applies to scale limits. Omit thousands separators and use up to 15 significant digits for JSON. For higher precision keep original measurements and use a suitable tool. Verify a known value before interpreting results.
- Blanks count as missing. Declare additional codes such as `--missing NA --missing -99` only when supported by the codebook. Empty lines are skipped. Rows containing delimiters count.
- `--id` requires a unique non-empty ID per row. `--paired` requires this option and two columns in time order. Check that values belong to the same person. Join long-format data on verified keys first.
- Add `--by gruppe` for separate group summaries. Missing group labels appear as `null`. Group labels are disclosed, IDs are omitted. Check sharing risks even for aggregates.
- `n` and `missing` count observed and unavailable measurements. Quartiles use inclusive linear interpolation. Sample variance uses n − 1 for `sample_sd`. Below two observations quartiles and standard deviation are `null`. With no observations all computed descriptive measures are `null`.

## Report the result

Give counts, estimate, unit, direction and practical meaning. For inference, report the method, assumptions, interval level and relevant test statistic, degrees of freedom and p-value. If an interval includes zero and a meaningful difference, the data leave both possibilities open. Distinguish percentage points from relative change. Moving from 20% to 25% adds five percentage points, a 25% relative increase.

Check at least one number against the raw data. Keep populations consistent across prose, tables and figures describing the same result. State which analyses ran. If data or tools are missing, give feasible calculations and a precise next step. Use [source checks](kildekontroll.md) for causal claims and the [research guide](forskningsarbeid.md) to document departures from the plan.
