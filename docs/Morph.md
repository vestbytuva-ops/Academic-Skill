# PowerPoint Morph on an editable slide

The [six-slide example](../skills/academic-skill/assets/research/evidence-talk.json) asks what students remembered a week after watching at double speed. In [Experiment 1, Table 2](https://castel.psych.ucla.edu/wp-content/uploads/sites/111/2021/11/ACP-Lecture-Speed-Murphy-2021-in-press.pdf#page=4), the group mean was 53% correct, compared with 59% at normal speed. These are means from this experiment. The pairwise analysis across test times in §3.2.2 does not establish equivalence.

| Slide 2 · 1.55 s | During Morph · 2.35 s | Slide 3 · 2.95 s |
| --- | --- | --- |
| ![The mean of 53% fills the centre.](../assets/readme/morph-start.jpg) | ![The same value shrinks and moves left.](../assets/readme/morph-between.jpg) | ![The 53% figure is on the left. A comparison and a qualification appear on the right.](../assets/readme/morph-end.jpg) |

These frames come from a PowerPoint video export with **one second per slide** for testing. The speaker notes in the deck allocate 117 seconds to the four content slides. The value is a text box named `!!Delayed`. Slide 4 has an editable PowerPoint chart with an embedded workbook. The three pictures above are documentation only.

## Generate a copy

From the repository root, with Python 3.10+ and `python-pptx` installed, run the following commands. Each output must be a new file.

```sh
cd skills/academic-skill
python scripts/lag_fagpresentasjon.py assets/research/evidence-talk.json talk.pptx --motion morph
python -S scripts/animate_powerpoint.py inspect talk.pptx
python scripts/lag_fagpresentasjon.py assets/research/evidence-talk.json fade.pptx --motion fade
python scripts/lag_fagpresentasjon.py assets/research/evidence-talk.json still.pptx
```

The transition belongs to slide 3. In the inspection report, check `transition_info` for `morph`, `byObject`, `850` ms and `fallback: fade`. Look for `!!Delayed` as a candidate in `morph_pairs`. An XML inspection establishes file structure. To confirm motion, play the file on the target device or check an export rendered by that application.

PowerPoint's [matching guidance](https://support.microsoft.com/en-gb/powerpoint/morph-transition-tips-and-tricks) calls for unique matching names and the same object type. A chart cross-fades. Use the editable chart for the evidence and a separate editable object for the moving highlight. See the [plan format](../skills/academic-skill/references/powerpoint-design.md) for adding effects to an existing deck.

## Reproduce the Windows playback check

From the **repository root** on Windows with desktop Microsoft PowerPoint, Windows PowerShell 5.1, system media codecs and the [development dependencies](../requirements-dev.txt) installed, choose a new local output folder. Run the test in an interactive desktop session where PowerPoint is available.

```powershell
python tools/verify_morph.py .venv/morph-check
```

[The Python test](../tools/verify_morph.py) builds three new decks and uses [a local PowerShell helper](../tools/render_morph.ps1) to open them without presentation windows. It exports each through [PowerPoint CreateVideo](https://learn.microsoft.com/en-us/office/vba/api/powerpoint.presentation.createvideo) at 540p and 30 fps, edits a question and saves a separate PPTX. It then reopens the copies to check text edits, pair names, chart data, notes, DOI hyperlinks, transitions and ZIP integrity. The media decoder runs in its own process. The decks, films, sampled frames and `measurements.json` stay in that folder. Office may put the local user's name in a saved copy. Review metadata before sharing.

The test measures this particular design. In each of 14 frames per version it counts teal pixels with green minus red greater than 55 and red below 165 in a vertical strip at x = 201–349 of a 960 × 540 frame. Both endpoints leave this strip empty. A cross-fade can shift the average position of the ink by fading one endpoint out and the other in. The test therefore requires over 1,000 pixels between endpoints in a Morph frame and fewer than 50 there in either control. If you change fonts, colours, slide timings or the example, inspect the frames and reconsider those thresholds.

### Observed on 29 December 2026

PowerPoint for Windows 16.0.20625.20254 opened the three generated decks and completed all three exports. The 42 sampled frames and three edited copies passed the checks.

| Version | PowerPoint effect | Setting after saving | Peak teal pixels between endpoints |
| --- | ---: | --- | ---: |
| Static | 0 | No transition | 0 |
| Fade | 3849 | Fade, 400 ms | 0 |
| Morph | 3954 | Objects, 850 ms, Fade fallback | 4,059 |

In the Morph export, mean x moved from 471.2 to 281.5 to 111.1 pixels in the three frames above. A separate two-slide check also preserved [Words and Characters](https://learn.microsoft.com/en-us/openspecs/office_standards/ms-pptx/22e711ee-35a7-42cb-b87c-1c277ec11070) at 900 ms after opening and saving. Only Objects underwent the frame comparison.

The [PowerPoint extension](https://learn.microsoft.com/en-us/openspecs/office_standards/ms-pptx/a54fd7b7-04d6-4d16-bbdd-b20b2b99578c) is written in a compatibility choice alongside a standard Fade fallback. In a separate check, we simulated a reader that lacks the extension by keeping the original `mc:Fallback` transition alone in a temporary copy of slide 3. PowerPoint opened that copy as Fade (3849), with the 53% text box and native chart intact. This checks that the embedded alternative is usable when selected. Support [varies by client and version](https://support.microsoft.com/en-us/powerpoint/training/use-the-morph-transition-in-powerpoint). This run verified Windows PowerPoint video rendering and saved package contents. It did not test a live projector, interactive Slide Show, fallback selection in an older client, PowerPoint on other platforms or third-party importers. Supply a static copy for reduced motion, print or unknown support. Use the explicit Fade file when a small transition is appropriate.
