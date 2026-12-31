# Two editable lessons

Start each PowerPoint in slide show view. The large answers are internal slide links. Click a choice, then click the slide background to reveal the next explanation. Use the return link to revisit the decision. The same material can be read in slide order on paper. Both examples use original fictional material.

## Which four comes first?

[Presentation in Bokmål](lessons/search.pptx) · [Linear video preview](lessons/search-preview.mp4) · [Editable plan](../skills/academic-skill/assets/code/search-talk.json) · [Algorithm and exercise](../skills/academic-skill/references/academic-programming.md)

![The class chooses between stopping at index three or looking to the left.](lessons/search-2.png)

The goal is to justify the **first** position at which a value can be inserted before its equals. Indices start at zero. Ask a learner which of the three fours is the first and why stopping at the first comparison can fail. One choice takes the class to a counterexample. The other starts a trace.

![The initial midpoint is at index three.](lessons/search-4.png)

On slides 4 through 6, ask for the next bound before clicking. The comparison appears, followed by the update and explanation. The unknown half-open interval shrinks. The boundary itself can still be the answer. The moving marker identifies the current midpoint in text as well as colour. The numbers remain editable PowerPoint text.

![Only the first element remains to be compared, so the next lower bound will be one.](lessons/search-6.png)

Try a new target on slide 8. The learner now needs to find an insertion position for a number that is absent. Ask why a value can have a valid insertion position even when the search never finds a match.

The [video](lessons/search-preview.mp4) is a quick visual check exported by PowerPoint. It plays all branches in sequence. Use the presentation file to make choices or control the timing. For a different list, change the plan, recompute the number of steps and check the wording, notes, sample data and return links together.

## One cup remains

[Presentation in Nynorsk](lessons/reading.pptx) · [Editable plan](../skills/academic-skill/assets/research/close-reading.json) · [Teaching guide](../skills/academic-skill/references/teaching.md)

![Two readings of the same sentence, someone is expected or someone is missed.](lessons/reading-3.png)

Read “Eg sette fram to koppar. Den eine står der enno.” Allow both interpretations. Ask what would change if the final word disappeared. A learner who notices time passing can try to connect it to waiting. A learner who notices the shift from two cups to one can explore absence. Both destinations repeat the quotation, identify the source and label the added emphasis. The final task uses a different line.

![The word enno is highlighted in an otherwise unchanged quotation.](lessons/reading-4.png)

## Make your own copy

From the repository root with Python 3.10+ and `python-pptx` installed, use new output names. Omitting `--motion guided` gives a version without motion. The links, titles, sources and speaker notes stay in place.

```sh
python skills/academic-skill/scripts/lag_fagpresentasjon.py skills/academic-skill/assets/code/search-talk.json new-search.pptx --motion guided
python skills/academic-skill/scripts/lag_fagpresentasjon.py skills/academic-skill/assets/research/close-reading.json new-reading.pptx --motion guided
python skills/academic-skill/scripts/check_slides.py new-search.pptx
python skills/academic-skill/scripts/check_slides.py new-reading.pptx
```

The [plan reference](../skills/academic-skill/references/fagpresentasjon.md#let-the-audience-choose-and-predict) covers other languages, timing and additional layouts. To check the numerical example independently run `python skills/academic-skill/scripts/search_lab.py trace 4 2 4 4 4 7 9 12`. The three midpoint indices should be 3, 1 and 0, with final insertion index 1.

## What PowerPoint reported

The two files were opened read-only in PowerPoint for Windows 16.0, build 20625. The [geometry and text check](../skills/academic-skill/scripts/check_slides.py) found no overlap, text overflow or declared text contrast issues. Each saved receipt is bound to its exact file. The [regression tests](../tests/test_lesson_slides.py) compare the embedded text, notes, links and measurements against the plans.

| Deck | Slides | Text readings | Internal links | Native effects | Morph transitions |
| --- | ---: | ---: | ---: | ---: | ---: |
| [Search bounds](lessons/search-bounds.json) · [Native controls](lessons/search-native.json) | 11 | 116 | 8 | 10 | 2 |
| [Reading bounds](lessons/reading-bounds.json) · [Native controls](lessons/reading-native.json) | 7 | 30 | 4 | 4 | 0 |

The [desktop measurement tool](../tools/measure_slides.ps1) exports slide images and native text bounds. The [lesson inspector](../tools/inspect_lesson.ps1) records the internal link destinations, trigger order and durations. Its optional `-Video` flag exports a silent linear sample. In the search preview, the first comparison is hidden at 6.35 seconds and visible at 7.50 seconds. At 8.36 seconds the marker is between the first two tested positions. These checks do not establish live audience interaction, screen-reader behaviour or playback in other clients. The [broader slide checks](Slide-checks.md) describe what to test on the intended device.
