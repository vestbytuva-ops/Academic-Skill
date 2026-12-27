# Academic presentations

For a conference talk, seminar, defence or project presentation, identify the question, audience and speaking time. Use [presentation planning](presentasjoner.md) for talking points and [PowerPoint design](powerpoint-design.md) for layout and requested animation.

## Build an argument

Decide which question the audience should be able to answer afterwards. Explain what was known, where the uncertainty lay and what this work adds. For a short briefing, lead with the finding and spend the remaining time showing the evidence. In a defence, include enough detail about the sample, method and main limitation for the audience to judge the inference.

Give each content slide an informative title such as “The reading room recorded twelve visits on Monday”. Read the titles in sequence. At each transition, check whether the next slide answers, qualifies or follows from the previous one. Put a qualification on the same slide as a finding when it changes how the audience should interpret the title.

## Keep evidence close to the claim

- A single figure, table or illustration may carry the result. Highlight the part the speaker will discuss with a legible label, contrast or brief note.
- Include units, groups and the basis for comparison. Use a chart to show patterns or a table where exact values matter. Check captions and axis labels at projection size. Check [scope and numbers against sources](kildekontroll.md) and [scales and interval definitions](forskningsfigurer.md).
- Cite each borrowed result and graphic on the slide where it appears. Place the source and location below the graphic. Give full references after the conclusion or in separate notes if required. Reuse the [research log](forskningsarbeid.md) where available.

## Rehearse and review

Keep details and short transitions in the speaker notes. Split dense slides before reducing type size. Budget time for transitions and the closing answer. Return to the conclusion for questions. Reserve sensitivity analyses, alternative explanations and detailed methods for backup slides where useful.

Rehearse at display size. Check contrast, sequence, citations, units and agreement between charts and titles. Reopen an editable file to check the native chart and speaker notes. In a text-only client, provide titles, figure descriptions, sources and talking points in Markdown.

## Build an editable PowerPoint

Copy the [fictional slide plan](../assets/fagpresentasjon.json). Supply a title, points, notes and optional `seconds` for each content slide. Set `language` to the requested output language. The helper accepts `nb`, `nn`, `en`, `en-GB`, `de`, `fr`, `es` and `pt-BR`, plus `nb-NO`, `nn-NO`, `en-US`, `de-DE`, `fr-FR` and `es-ES`. Older plans without a language default to `nb`. Language controls generated headings, continuation text, time labels and document metadata. Supply the actual text in the desired language.

- Define each source once under `sources` with a short citation in `short` and the full entry in `reference`. Use the IDs in `citations`. Only cited sources appear in the bibliography. Nynorsk, German, French, Spanish and Brazilian Portuguese add singular and plural source labels automatically. English and Bokmål keep the supplied citation lines.
- For an editable column chart, give `chart` a `category`, `unit`, `values`, `source` ID and precise `location`. Supply each observation as a label and JSON number, such as `["Monday", 12.5]`. PowerPoint controls the display of numeric separators. The helper keeps numbers editable and cites the source below the chart.

Run the [builder](../scripts/lag_fagpresentasjon.py) from the skill directory with Python 3.10 or later and `python-pptx`. If needed, install the library in your project environment with `python -m pip install python-pptx`. Choose a new output filename.

```sh
python scripts/lag_fagpresentasjon.py assets/fagpresentasjon.json talk.pptx
```

When points overflow, the helper adds continuation slides and keeps the chart and notes on the first slide in that section. Check the final count and readability before planning transitions, animation or timing. Use another presentation tool for a required template, table, chart type or output language outside this helper's scope.
