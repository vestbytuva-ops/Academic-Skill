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

When points overflow, the helper adds continuation slides and keeps the chart and notes on the first slide in that section. Check the final count and readability before planning transitions, animation or timing. Use another presentation tool when the required template, chart type or table structure falls outside this helper's scope.

## A finding, a comparison and a limit

Start from the [worked talk](../assets/research/evidence-talk.json). In [Murphy et al., Table 2](https://castel.psych.ucla.edu/wp-content/uploads/sites/111/2021/11/ACP-Lecture-Speed-Murphy-2021-in-press.pdf#page=4), the delayed mean was 53% at double speed. Ask what is missing before showing the normal-speed mean of 59%. Keep the six-point descriptive gap distinct from the statistical comparison. Then show the other groups on the same scale and use the study instructions to ask how taking notes might change the result. For a new topic, replace every number, title, location, quote, note, description and reference together. Trace each to the [research ledger](research-search.md).

For an original design, sketch two different readings of the same evidence. A question followed by a reveal gives learners time to predict. A result followed by a full comparison helps an expert audience judge the data immediately. Pick the one that serves the audience and available time. A [claim backed by visible evidence](https://writing.engr.psu.edu/assertion_evidence_EA.html) often works well for results. Let a [timed quotation](video-research.md) lead when the wording itself is under examination.

### Optional fields in the slide plan

| Field | How to use it |
| --- | --- |
| `theme` | Choose `classic` for a plain deck, `editorial` for a dark opening with light results, `studio` for technical material with a bold numerical focus, or `journal` for close reading with serif display type. |
| `series` and `cover_mark` | Optional with `studio` and `journal`. Use the course or series as a short running title and up to three characters for a meaningful initial, symbol or value. Keep the main title short enough for the remaining column. |
| `sources.ID.url` | Use a stable public HTTP(S) link. The helper removes known ChatGPT referral fields, adds a bibliography hyperlink and includes the cleaned URL in the notes. Check access, redirects and private parameters yourself. Keep the full bibliographic text in `reference`. |
| `focus` | Set `id`, `value` (one line, at most seven characters), `label`, `source` and `location`. Use the same ID, source and value on adjacent slides. Leave `points` out on one slide and add a short comparison on the other. |
| `quote` | Supply a short authorized `text` with quotation marks, `source`, precise `location` and an optional discussion `prompt`. To underline and colour a word or phrase, set `emphasis` to a unique verbatim substring in a single line. Identify your highlighting. Keep the original language and put labelled translations in notes. Verify the exact words first. |
| `chart.scale` | Set `[minimum, maximum]` to cover zero and every value. For comparisons keep the same limits and units across slides. |
| `chart.emphasis` and `chart.alt` | Name one unique category for a contrasting fill and outline. Write a concise description giving the comparison, units and trend. Check it against the data after edits. |

Use at most one of `focus`, `quote`, `chart` and `layout` per slide. In a new folder or with unique output names, run these commands from the skill directory.

```sh
python scripts/lag_fagpresentasjon.py assets/research/evidence-talk.json still.pptx
python scripts/lag_fagpresentasjon.py assets/research/evidence-talk.json talk.pptx --motion morph
python scripts/lag_fagpresentasjon.py assets/research/evidence-talk.json gentle.pptx --motion fade
python -S scripts/animate_powerpoint.py inspect talk.pptx
```

Motion is optional. The `fade` and `morph` modes apply to adjacent matching focus pairs. The example has six slides and 117 seconds of timed notes, with the transition into slide 3. The builder checks pair identity after pagination. Morph uses Objects at 850 ms with a Fade compatibility branch. Explicit Fade uses 400 ms. For other timing, first export the static deck and use a [custom plan](powerpoint-design.md). Choose static for reduced motion.

New presentations omit the template editor and blank preview. They use the creation time in UTC and count slides and notes after pagination. Saving a copy in Office may add your account name. Check document properties, notes and embedded data before sharing. Applying a transition to an existing file preserves its metadata.

Before delivery, review the actual output at thumbnail size and projected size. Read each title and number without the transition. Inspect line breaks, overlap, missing glyphs, citation legibility and any cropped data labels. Check [accessibility](https://support.microsoft.com/en-us/accessibility/powerpoint/make-your-powerpoint-presentations-accessible-to-people-with-disabilities), including slide titles, reading order, meaningful links, contrast and text alternatives. Open the embedded data, test links, verify notes and try presentation mode in the intended player. Report what was checked and any missing tests. An XML match alone cannot establish playback.

## Choose an exhibit for the question

The [route study](../assets/research/route-study.json) is a nine-slide exercise. Follow the same quantity through the source, speaking notes and graphic. For a signed comparison, say what was subtracted from what. For a percentage, keep the numerator and the eligible population visible. Separate observations from a proposed study.

Use `layout` for one of the following structures. Each takes a `kind`, `source` and `location`. Put commentary in `notes` and keep each label short. All use editable PowerPoint components.

| Audience question | Layout and fields | Check before presenting |
| --- | --- | --- |
| Who reached the next stage? | `process` with two to four `stages`. Each needs a `value`, `label` and, except the last, a `to_next` description for the connecting arrow. | Does the arrow represent selection, time or a hypothesized relationship? Describe it without relying on direction or colour alone. |
| What changes if we use a different denominator? | `comparison` with three `headers`, one to four `rows` of three strings, a descriptive `alt` and `align` set to `numbers` or `text`. The first column names the dimension. | Keep units and precision consistent. Name both sources using `right_source` and `right_location` together if the second column of evidence has a different origin. |
| When did each measurement occur? | `timeline` with two to four `events` containing `when` and `event`. The reader sees the order supplied. ISO calendar dates must be chronological. | Row spacing shows sequence. Use an actual time axis if elapsed time matters. |
| How could we tell rival explanations apart? | `case` with a `situation` and two `alternatives`, each containing an `explanation` and a `test`. | State the observation, then propose evidence that could distinguish the accounts. Avoid claiming a test was run. |
| Which explanation should we explore next? | `choice` with a `prompt`, an optional short `example` and two or three `options`. Each option has a `label` and a distinct `target` slide ID. | Ask for a reason before clicking. Give a useful way back and a sensible reading order for print. |
| Why did the search boundary move? | `search` with three to nine sorted integer `values`, integer `target`, one-based `step` and a short `reason`. Numbers can be up to three characters. | The [search lab](academic-programming.md) computes indices, comparisons and updates. Check the written reason against that step. Index order stays left to right. |

Set `opening_notes` for a native cover cue. Choose a language tag and supply `labels` with all five keys `references`, `duration`, `continued`, `source` and `sources` for another language. Set `direction` to `rtl` for right-to-left paragraphs and mirrored process stages. Check dates, chart axes, formulas, mixed scripts and imported fonts in the final client. Localized labels do not translate the supplied content.

## Let the audience choose and predict

Use the [interactive lesson](../assets/code/search-talk.json) as a worked example. A slide with `id` can be a destination for a choice or a footer `jump` such as `{"label":"Try again","target":"question"}`. Use distinct local IDs. Links remain active without motion. The builder resolves them after pagination. Time each likely path separately. The printed duration sums all timed entries, including alternative branches.

For literature, the [Nynorsk close reading](../assets/research/close-reading.json) keeps a quotation intact while readers choose between two defensible interpretations. Each path highlights a different phrase with a labelled editorial emphasis. Practise the same technique with a new line at the end.

```sh
python scripts/lag_fagpresentasjon.py assets/code/search-talk.json lesson.pptx --motion guided
python scripts/lag_fagpresentasjon.py assets/code/search-talk.json handout.pptx
python scripts/check_slides.py lesson.pptx
python -S scripts/animate_powerpoint.py inspect lesson.pptx
```

With `guided`, a process reveals an arrow followed by its stage and label. A timeline reveals one date and event together. A case pairs an explanation with its proposed test. A quotation leaves the discussion prompt for the next click. A search reveals the comparison, then the update and reason together. The probe moves with a 720 ms Morph only between consecutive steps of the same search and source. A Fade fallback is included. Keep answer choices visible from the start.

Trace every path, even in a plan-only response. State what stays visible on each destination, including the source line, relevant units and denominator if that slide still interprets the evidence. Give a new exercise its own label. When building the file, verify the paths in slideshow mode if available. On a missed prediction, ask which piece of evidence would change the answer. On a correct prediction, change one condition to test transfer. Make each destination self-contained for viewers following the linear sequence.

## Inspect a saved result

```sh
python scripts/lag_fagpresentasjon.py assets/research/route-study.json study.pptx
python scripts/check_slides.py study.pptx
```

The [checker](../scripts/check_slides.py) inspects the generator's native titles, object order, graphic descriptions, table headers, source footers, margins, geometry and direct text colours. A comparison with support in another language still needs a reader. Open the editable chart data and check the literal category labels, values, units and source below the plotted range. A default chart description lists the data. Supply a concise `alt` that explains the relationship.

An overlap appears with the slide number and two shape IDs. For a deliberate overlap only, pass `--intent intent.json` with a specific reason such as `{"overlaps":[{"slide":2,"shapes":[4,7],"reason":"The label sits inside the boundary of its photograph."}]}`. This leaves clipping, margins and all other pairs subject to checks. Stale reasons trigger review.

Exit 1 means inspect the findings. Exit 2 means the input or environment prevented the check. `rendered: false` means there are no measurements from an actual renderer. Even a clean report cannot see font substitutions, chart label collisions, every language's reading conventions or whether a citation actually supports a title. Inspect the rendered slides at audience size. Use a static copy for reduced motion. Report the application and checks performed.
