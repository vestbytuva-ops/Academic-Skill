# PowerPoint design and animation

<a id="powerpoint-design-og-animasjon"></a>

Use this workflow for PowerPoint files, visual revision and animation requests. Use the [presentation guide](presentasjoner.md) for content and speaking time and [Office files](office-filer.md) for access and preserving an original.

<a id="velg-et-visuelt-uttrykk"></a>
## Choose a visual approach

1. Decide what the audience should see, understand or compare. Consider audience, display, speaking time and supplied template. Use widescreen only when appropriate and not otherwise specified.
2. Choose typography, colors, margins and imagery for the subject. Give each composition a clear focal point: a main image, a figure or a text hierarchy. Vary layouts to fit content, such as a typographic opening, a wide source image or a chart with room to read axes.
3. Keep text, diagrams and tables editable where tools permit. Use imagery that explains or contextualizes content, with a known provenance. Keep source, unit and qualification where the audience needs them.
4. Plan motion with the speaking notes: what appears initially, what each click adds and what remains afterward. Name concrete objects and choose effects before exporting.
5. Follow every path from an audience choice to its explanation. If an answer still interprets the same source or figure, keep the source and essential context on the answer slide. Include this even in a plan without a file.

| Content | Visual treatment |
| --- | --- |
| Text or image analysis | Start with an image or quotation. Give the source room when the audience must examine a detail; place interpretation beside it with clear separation. |
| Data and results | Give the main graph room for axes and labels. Highlight the finding discussed. Keep scale and color meanings consistent on slides being compared. |
| Process or explanation | Build one figure with fixed anchors and a consistent flow direction. Emphasize the important transition, cause or change. |

Review thumbnails and full-size slides. Check pacing between sparse and dense slides. Align margins across comparisons; shorten text instead of shrinking it beyond readability.

<a id="velg-et-fortellergrep-før-du-velger-tema"></a>
### Choose the story before the theme

Sketch two possible narratives for the same evidence. Options include:

- **Question and reveal.** Show one value with its unit, group and time. Ask for a comparison; move the value aside, add that comparison and explain uncertainty. The [editable example plan](../assets/research/evidence-talk.json) follows one number through the argument.
- **Claim and counterexample.** State what the material shows, then use a full-width chart. Show the strongest objection with the same axes and units. Expose the data basis and uncertainty before narrowing the conclusion.
- **Close reading.** Center a checked short quotation or authorized excerpt. Distinguish source words from interpretation by position and type size. Include page or [time range and version](video-research.md); show context before interpretation and provide a text description when an image carries meaning.
- **Choice and retry.** Have the audience justify one of two or three options, with a separate PowerPoint slide for each and a path back after a counterexample. In the [search exercise](../assets/code/search-talk.json), a marker follows a calculation and the class tries another value. See [clicks and transitions](fagpresentasjon.md#let-the-audience-choose-and-predict).

Choose the clearest approach that remains legible and conveys the evidence. Keep meaning in print too. Mark important data by shape as well as color. Do not make a graph or quotation appear more certain than its source permits. See the [academic presentation guide](fagpresentasjon.md) for plan fields, quotations, alt text, source links and motion choices.

<a id="velg-bevegelse-etter-innholdet"></a>
## Match motion to the content

| Goal | Technique |
| --- | --- |
| Explain one step at a time | Fade in on click, with the explanation beside its object. |
| Show time direction or a growing column | Reveal along the reading direction or value axis. Show axis, unit and comparison first. |
| Focus from overview to detail | Morph between two slides. Retain a common object that moves or resizes; reveal new explanations afterward. |
| Replace a provisional statement or figure | Fade it out before introducing the next. Place the click where the spoken explanation changes. |

Try 250–500 ms for a fade in, 400–650 ms for a directional reveal and 600–900 ms for Morph, then adjust for reading time and movement. Use a quiet Fade or static emphasis when the user prefers less motion. For a live talk, clicks let the speaker control pace. See Microsoft's [animation timing guide](https://support.microsoft.com/en-us/powerpoint/set-the-start-time-and-speed-of-an-animation-effect).

<a id="lag-en-redigerbar-powerpoint-fil"></a>
## Create an editable PowerPoint file

Create or open the deck with available presentation tools. If they can add the requested effects and export them in the final file, use them. Otherwise export a normal editable `.pptx` and apply the [animation script](../scripts/animate_powerpoint.py) with Python 3.10 or later, delivering the animated copy. The script uses the standard library and can process decks exported by different tools.

1. Name objects in the selection pane or editor. Run `inspect` after export to find actual names and IDs in the file; slide numbers follow presentation order.
2. Add one entry for each animated slide under `slides` in a JSON plan. Start with the [sample plan](../assets/powerpoint-animasjonsplan.json). For Morph, make two consecutive slides with the same object type and unique name beginning `!!`, for example `!!Utvalg`. Move or resize the object on the slide receiving the transition; keep it visible on both. Morph belongs on the second slide. See Microsoft's [Morph naming guide](https://support.microsoft.com/en-gb/powerpoint/morph-transition-tips-and-tricks).
3. Run `apply` to a separate output file. Use `--replace-existing` only when asked to replace a slide's whole animation or transition block. Inspect existing effects, transition sound and automatic advance before replacing them.
4. Inspect layout and legibility before and after processing. If PowerPoint is available, open the animation pane and play the final slideshow: verify initial state, concurrent effects, click order and Morph object matching. State only checks actually performed. The file also includes a Fade fallback for viewers without Morph support. See [supported versions](https://support.microsoft.com/en-us/powerpoint/training/use-the-morph-transition-in-powerpoint).

Run from the skill directory or supply actual paths:

```sh
python scripts/animate_powerpoint.py inspect source.pptx
python scripts/animate_powerpoint.py apply source.pptx plan.json animated.pptx
```

| Plan field | Value |
| --- | --- |
| `slide` | One-based slide number in presentation order |
| `transition.effect` | `fade` or `morph`; Morph needs a preceding slide |
| `transition.option` | Optional for Morph; defaults to `byObject`. Use `byWord` or `byChar` for moving words or characters. |
| `transition.match` | Optional unique `!!Name` entries expected on both Morph slides |
| `transition.duration_ms` | Optional milliseconds; default 650 |
| `animations[].target` | Exact object name or numeric shape ID from `inspect`; use ID for duplicate names |
| `animations[].effect` | `fade-in` (default), `fade-out`, `wipe-from-left`, `wipe-from-right`, `wipe-from-top`, `wipe-from-bottom` |
| `animations[].start` | `on-click` (default) starts a click group; `with-previous` shares the prior effect's timing group; `after-previous` waits for the preceding group. Either of the latter as the first effect starts on slide entry. |
| `animations[].duration_ms` | Optional milliseconds; default 400 |
| `animations[].delay_ms` | Optional offset from the start of the timing group; default 0 |

The sample plan uses three slides. Name the question `Spørsmål` on slide one, and the main image `!!Utvalg` on both of the first two slides so it can move. On slide two, `Måleserie` and `Måleenhet` appear together before `Funn` fades in. On slide three, `Foreløpig utsagn` fades out before `Avgrenset konklusjon` appears. These names match the Norwegian example assets and must not be translated without changing the assets too.

If available tools can make only a static file or script, deliver what the user can use. Include a short plan listing object, effect, start and duration if animation was requested.

<a id="sjekk-hva-som-faktisk-passer-sammen"></a>
### Check what can actually Morph

Duplicate a slide and change only the elements needed to explain a difference. To verify the matched names in a file, use a plan like this for the [example deck](../assets/research/evidence-talk.json) exported without motion:

```json
{
  "slides": [
    {
      "slide": 3,
      "transition": {
        "effect": "morph",
        "option": "byObject",
        "match": ["!!Delayed"],
        "duration_ms": 850
      }
    }
  ]
}
```

With `match`, the script stops if a name is missing, duplicated, refers to different object types or needs manual review. This check covers named objects only; PowerPoint may match other objects automatically. Older plans without `match` still work. Choose [objects, words or characters](https://learn.microsoft.com/en-us/openspecs/office_standards/ms-pptx/22e711ee-35a7-42cb-b87c-1c277ec11070) according to what the audience should follow. Keep an academic quotation readable as a whole.

`inspect` shows `transition_info` and `morph_pairs`. `candidate` means the name and type appear to match. Look for `missing`, `duplicate`, `type_mismatch`, `inspect_manually` and `chart_cross_fades`. Editable charts may crossfade; if one finding should be followed, keep the chart and move a separately named marker.

Check three stages separately: inspect the transition and fallback in the file; open and save a copy in the target application and check text, chart data, links and notes; then play the transition and follow the object. Say which stages you actually checked. If the recipient's application is unknown, offer a static copy. An embedded Fade fallback does not guarantee every application uses it.
