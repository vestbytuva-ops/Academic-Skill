# What the slide checks can establish

[Editable PowerPoint](slides/route-study.pptx) · [Objects Morph](slides/route-morph.pptx) · [Explicit Fade](slides/route-fade.pptx) · [Source plan](../skills/academic-skill/assets/research/route-study.json)

The same 24 people averaged 8.0 minutes on task A and 6.5 minutes on B in this **synthetic classroom exercise**. B minus A is −1.5 minutes. The tasks differed in length. A proposed follow-up separates a practice hypothesis from the observation. Recreate the two-page source with [scan_trial.py](../tools/scan_trial.py) and follow the [visual evidence trial](Validation.md#visual-evidence-trial-31-december-2026).

| Who completed both tasks? | Which denominator answers the question? |
| --- | --- |
| [![Three editable stages show 60 invited, 36 responses and 24 people timed.](slides/slide-04.png)](slides/slide-04.png) | [![The table compares 24 of 60 with 24 of 36.](slides/slide-06.png)](slides/slide-06.png) |
| [![Mean times for the same participants were eight and six and a half minutes.](slides/slide-05.png)](slides/slide-05.png) | [![Two possible explanations each have a different test.](slides/slide-07.png)](slides/slide-07.png) |

Open the other Windows PowerPoint previews for the [question](slides/slide-01.png), [difference](slides/slide-02.png), [interpretation](slides/slide-03.png), [follow-up](slides/slide-08.png) and [references](slides/slide-09.png). Office used a decimal comma for the chart on this machine. The workbook retains 6.5 as a number. The text on the slides follows the source plan.

## Reproduce the checks

Use a checkout with the [development dependencies](../requirements-dev.txt). Run from the root and choose new local folders. The first command checks the distributed static example against the [saved measurements](slides/bounds.json). The second regenerates all four valid decks without starting PowerPoint.

```sh
python skills/academic-skill/scripts/check_slides.py docs/slides/route-study.pptx --measurements docs/slides/bounds.json
python tools/slide_trials.py ../layout-check
```

For an independent desktop check on Windows, use the following commands. They generate fresh files from the included exercises only. Each motion run uses three PowerPoint video exports and creates edited copies. Keep private PowerPoint output out of version control. Office can write account metadata when saving.

```sh
python tools/slide_trials.py ../native-check --powerpoint
python tools/verify_morph.py ../route-motion --route
python tools/verify_morph.py ../paper-motion
```

### PowerPoint 16.0 build 20625 on Windows, 31 December 2026

| Exercise | Slides | Native text measurements | Text runs checked for contrast | Findings |
| --- | ---: | ---: | ---: | --- |
| Route study | 9 | 52 | 55 | No flags. Twelve measurements were cell dimensions. |
| Japanese | 3 | 11 | 11 | No flags. The diagram reads left to right. |
| Arabic | 3 | 11 | 11 | No flags. The diagram reads right to left. |
| Nynorsk | 4 | 9 | 13 | No flags after adding end padding. The source follows the continuation. |
| Deliberate overflow | 9 | 52 | 55 | The second slide's title exceeded its box by 236.16 pt. |

The valid decks had 19 slides and 83 text measurements. Earlier runs exposed three overlapping frames, timeline end spacing and a long Nynorsk line. The revised examples passed without an overlap exception. The coordinating agent inspected all nine English previews, the Japanese and Arabic diagrams and the Nynorsk text. Other scripts, substitutions and later edits need fresh review.

PowerPoint's [Slide.Export](https://learn.microsoft.com/en-us/office/vba/api/powerpoint.slide.export) produces the previews. The desktop test compares [text bounds](https://learn.microsoft.com/en-us/office/vba/api/powerpoint.textrange.boundheight) with saved frames in points. It tolerates 1.5 pt of overhang. Bounds are tied to the exact PPTX bytes. PowerPoint reports cell text relative to its anchor, so cell checks compare width and height only. Inspect internal alignment, actual chart labels, theme hyperlinks, cropped visual elements and reading order in the target client. The structural check uses a 12 pt edge margin and a half-point tolerance. Its opaque text contrast thresholds use [WCAG 2.2, 1.4.3](https://www.w3.org/TR/WCAG22/#contrast-minimum) as a screening aid. These checks cannot certify accessibility. Use the [PowerPoint Accessibility Checker](https://support.microsoft.com/en-us/accessibility/powerpoint/make-your-powerpoint-presentations-accessible-to-people-with-disabilities) and test with assistive technology.

## Does the number move?

Only the transition into slide 3 moves the editable number aside so the audience can read its interpretation. A static version carries the whole explanation. In each example, 14 frames per mode were decoded from [PowerPoint's own video export](https://learn.microsoft.com/en-us/office/vba/api/powerpoint.presentation.createvideo). The test counts teal pixels between the two endpoints so a simple cross-fade cannot pass by moving only the colour centroid.

| Example and saved observations | Static | Fade (400 ms) | Objects Morph (850 ms) |
| --- | ---: | ---: | ---: |
| [Route study](slides/route-motion.json) | 0 | 0 | 2,242 |
| [Lecture speed study](slides/paper-motion.json) | 0 | 0 | 4,059 |

The six exports yielded 84 sampled frames. PowerPoint reopened all six edited copies. The route test changed the first data-row label and the last table cell. Checks confirmed the signed difference, chart values, speaker notes and visible source locations. The lecture example checked an edited discussion prompt, DOI hyperlink and chart. Source files in this folder are original generator outputs. The edits were made only in local test copies.

This checks Windows video rendering, editing and reopening. Interactive projection, automatic fallback selection on an older reader, macOS, web and LibreOffice playback remain unverified. See [the compatibility test](Morph.md) for the separate forced Fade trial. Use the static copy when reduced motion is important.
