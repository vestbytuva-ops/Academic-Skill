# Research figures

Start with the question, the comparison readers need and where they will see the figure. Label a conceptual sketch as such. Use documented values for a results figure.

## Choose the display

| Reader's question | Possible figure | What to check |
| --- | --- | --- |
| How did the same units change? | Connected points for each unit when safe to display | Match observations correctly and explain attrition. |
| How do estimates differ? | A point and horizontal interval per group | Keep units and interval types consistent within the panel. Show a relevant reference value. |
| What is the distribution? | Dot plot, histogram or box plot | Explain bins and boundaries. Protect identifiable observations. |
| Are two measures associated? | Scatter plot | Check outliers and overplotting. State the method and evidence for a fitted line. |
| How many observations fall in each category? | Bar chart or table | Start bar lengths at zero. Preserve categories with zero counts and distinguish missing observations. |
| How does a process or model work? | [Editable flowchart](visuelle-arbeidsmater.md) | Explain arrows and distinguish hypotheses from observed associations. |

## Verify values and scales

1. Trace each series to its table, file, sheet and cell range or analysis code. Record the version, sample, units, timing, signs and conversions. Use [quantitative analysis](kvantitativ-analyse.md) for raw data.
2. Use the same scale across directly comparable panels. Mark logarithmic scales. Explain the value for no difference, usually 0 for a difference and 1 for a ratio. Keep all interval endpoints visible.
3. Distinguish standard deviations, standard errors, confidence intervals and ranges. Keep asymmetric limits. If the type is unknown, ask for the definition or show only confirmed estimates. Two group intervals alone cannot establish the interval for their difference.
4. Support colour with direct labels, line styles or symbols. Write short alternative text describing the comparison and key pattern. Offer a table of values where useful.

## Deliver the figure and caption

Identify the measure, population, time, sample size where known, symbols, intervals and source. Keep interpretation in the surrounding prose. Identify missing information and avoid causal claims beyond the design.

Read back the smallest and largest values, a point from each series and interval endpoints. Check direction and denominators against the results text. Where possible, inspect the export in another viewer at final size for clipping, label placement and contrast. Keep an editable original when needed. Use [data reports](datarapporter.md) for native Office charts and [academic presentations](fagpresentasjon.md) for slides.

## Draw an editable interval plot

Copy the [fictional figure plan](../assets/intervallfigur.json). Supply a `title`, a `category` heading for the rows, an `axis` stating the measure, unit and direction, an `interval` heading defining the limits and a complete `source` line. An optional numeric `reference` draws a dashed line. Omit it if no reference applies.

Set `language` explicitly for the desired output. Use `nb`, `nn`, `en`, `en-GB`, `de`, `fr`, `es` or `pt-BR`. The helper also accepts `nb-NO`, `nn-NO`, `en-US`, `de-DE`, `fr-FR` and `es-ES`. Older plans default to `nb`. The setting controls the decimal separator, interval connector, reference label and SVG language tag. These apply to the visible text and accessible description. Supply the title, headings and source in the desired language.

Each row needs a unique `label`, an `estimate` and the actual endpoint positions `low` and `high`. Keep a decimal point in JSON numbers in every language. For example, a French plan containing `{"label": "A", "estimate": 1.3, "low": 0.2, "high": 2.5}` displays `1,3 [0,2 à 2,5]`. Use this helper for linear scales where each estimate lies within its interval. It plots supplied estimates and bounds without calculating intervals or pooled effects.

Run the [plotter](../scripts/lag_intervallfigur.py) from the skill directory with Python 3.10 or later. Choose a new file in an existing folder.

```sh
python scripts/lag_intervallfigur.py assets/intervallfigur.json ../reading-scores.svg
```

Inspect the value column, axis and source at final size. Text, lines and dots remain editable in an SVG editor. When numbers change, edit the data copy and rebuild.

**Sample alternative text.** The difference in reading scores between groups A and B is largest after eight weeks, at an estimated 1.8 points. The intervals at baseline and follow-up include zero. These are fictional data.
