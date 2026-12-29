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

## A finding, a comparison and a limit

Start from the [worked talk](../assets/research/evidence-talk.json). In [Murphy et al., Table 2](https://castel.psych.ucla.edu/wp-content/uploads/sites/111/2021/11/ACP-Lecture-Speed-Murphy-2021-in-press.pdf#page=4), the delayed mean was 53% at double speed. Ask what is missing before showing the normal-speed mean of 59%. Keep the six-point descriptive gap distinct from the statistical comparison. Then show the other groups on the same scale and use the study instructions to ask how taking notes might change the result. For a new topic, replace every number, title, location, quote, note, description and reference together. Trace each to the [research ledger](research-search.md).

For an original design, sketch two different readings of the same evidence. A question followed by a reveal gives learners time to predict. A result followed by a full comparison helps an expert audience judge the data immediately. Pick the one that serves the audience and available time. A [claim backed by visible evidence](https://writing.engr.psu.edu/assertion_evidence_EA.html) often works well for results. Let a [timed quotation](video-research.md) lead when the wording itself is under examination.

### Optional fields in the slide plan

| Field | How to use it |
| --- | --- |
| `theme` | Keep the default `classic` or choose `editorial` for a dark opening, light results and contrasting quotation slides. |
| `sources.ID.url` | Use a stable public HTTP(S) link. The helper removes known ChatGPT referral fields, adds a bibliography hyperlink and includes the cleaned URL in the notes. Check access, redirects and private parameters yourself. Keep the full bibliographic text in `reference`. |
| `focus` | Set `id`, `value` (one line, at most seven characters), `label`, `source` and `location`. Use the same ID, source and value on adjacent slides. Leave `points` out on one slide and add a short comparison on the other. |
| `quote` | Supply a short authorized `text` with quotation marks, `source`, precise `location` and an optional discussion `prompt`. Keep the original language and put translations in the notes with a label. Verify the exact words first. |
| `chart.scale` | Set `[minimum, maximum]` to cover zero and every value. For comparisons keep the same limits and units across slides. |
| `chart.emphasis` and `chart.alt` | Name one unique category for a contrasting fill and outline. Write a concise description giving the comparison, units and trend. Check it against the data after edits. |

Use at most one of `focus`, `quote` and `chart` per slide. In a new folder or with unique output names, run these commands from the skill directory.

```sh
python scripts/lag_fagpresentasjon.py assets/research/evidence-talk.json still.pptx
python scripts/lag_fagpresentasjon.py assets/research/evidence-talk.json talk.pptx --motion morph
python scripts/lag_fagpresentasjon.py assets/research/evidence-talk.json gentle.pptx --motion fade
python -S scripts/animate_powerpoint.py inspect talk.pptx
```

Motion is optional. Only adjacent matching focus pairs receive it. The example has six slides and 117 seconds of timed notes, with the transition into slide 3. The builder checks pair identity after pagination. Morph uses Objects at 850 ms with a Fade compatibility branch. Explicit Fade uses 400 ms. For other timing, first export the static deck and use a [custom plan](powerpoint-design.md). Choose static for reduced motion.

New presentations omit the template editor and blank preview. They use the creation time in UTC and count slides and notes after pagination. Saving a copy in Office may add your account name. Check document properties, notes and embedded data before sharing. Applying a transition to an existing file preserves its metadata.

Before delivery, review the actual output at thumbnail size and projected size. Read each title and number without the transition. Inspect line breaks, overlap, missing glyphs, citation legibility and any cropped data labels. Check [accessibility](https://support.microsoft.com/en-us/accessibility/powerpoint/make-your-powerpoint-presentations-accessible-to-people-with-disabilities), including slide titles, reading order, meaningful links, contrast and text alternatives. Open the embedded data, test links, verify notes and try presentation mode in the intended player. Report what was checked and any missing tests. An XML match alone cannot establish playback.
