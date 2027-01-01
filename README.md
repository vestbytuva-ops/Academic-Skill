<p align="center">
  <img src="assets/icon.png" alt="Academic Skill" width="68" />
</p>

<h1 align="center">Academic Skill</h1>

<p align="center">
  <strong>Write in your own voice. Understand the idea. Try it on a new problem.</strong><br />
  One Agent Skill for students, teachers and researchers working with writing, evidence, code and presentations.
</p>

<p align="center">
  <a href="#install">Install</a>&nbsp;· <a href="#try-it">Try it</a>&nbsp;·
  <a href="#stronger-answers">Reasoning</a>&nbsp;· <a href="#deep-research">Deep research</a>&nbsp;·
  <a href="docs/Practice.md">Practice</a>&nbsp;· <a href="docs/Lessons.md">PowerPoint</a>&nbsp;·
  <a href="#choose-the-right-curriculum">Curricula</a>&nbsp;·
  <a href="docs/Validation.md">Checks</a>&nbsp;· <a href="README.nb.md">Norsk bokmål</a>
</p>

## Try two interactive lessons

<p align="center">
  <a href="docs/lessons/reading.pptx"><img src="docs/lessons/reading-4.png" width="48%" alt="Close reading in Nynorsk. The highlighted word enno means still in a short text about two cups." /></a>
  <a href="docs/lessons/search.pptx"><img src="docs/lessons/search-4.png" width="48%" alt="A binary search marker at index three in a sorted array containing three fours." /></a>
</p>

| Open in PowerPoint and start the slide show | What to try |
| --- | --- |
| [One cup remains · 7 slides in Nynorsk](docs/lessons/reading.pptx) | Choose between two readings of a passage. Examine what a single word changes, then try the technique on a new line. |
| [Which four comes first? · 11 slides in Bokmål](docs/lessons/search.pptx) | Pick a search strategy. Predict which boundary moves before clicking to reveal the next step. |

[Watch the short preview](docs/lessons/search-preview.mp4) · [Adapt and verify both decks](docs/Lessons.md) · [Try the coding exercise](skills/academic-skill/references/academic-programming.md)

## What do students remember at double speed?

In one experiment, students answered **53%** of questions correctly a week after watching at double speed, compared with **59%** at normal speed. Could we conclude that the two speeds are equivalent? The analysis does not establish that. [Read Table 2 and §3.2.2](https://castel.psych.ucla.edu/wp-content/uploads/sites/111/2021/11/ACP-Lecture-Speed-Murphy-2021-in-press.pdf#page=4)

<p align="center">
  <a href="assets/readme/evidence-chart.png"><img src="assets/readme/evidence-chart.png" width="620" alt="PowerPoint chart of delayed mean scores. Playback at 1×, 1.5×, 2× and 2.5× yielded 59%, 54%, 53% and 50% respectively." /></a>
</p>

[Follow the searches](skills/academic-skill/references/research-search.md) · [Check the evidence](skills/academic-skill/assets/research/web-ledger.json) · [Build the six slides](skills/academic-skill/references/fagpresentasjon.md) · [See the transition](docs/Morph.md)

## Install

**[Download Academic Skill 6.0.0](https://github.com/vestbytuva-ops/Academic-Skill/releases/tag/v6.0.0)** and choose the ZIP for your client below. Upload it directly. [Changelog](CHANGELOG.md) · [Website](https://academic-skill.netlify.app)

| Your import screen | Choose this file |
| --- | --- |
| Upload a skill | [academic-skill.zip](https://github.com/vestbytuva-ops/Academic-Skill/releases/download/v6.0.0/academic-skill.zip) |
| ChatGPT → New plugin | [academic-skill-chatgpt-plugin.zip](https://github.com/vestbytuva-ops/Academic-Skill/releases/download/v6.0.0/academic-skill-chatgpt-plugin.zip) |
| Claude → Plugins → Upload a plugin | [academic-skill-claude-plugin.zip](https://github.com/vestbytuva-ops/Academic-Skill/releases/download/v6.0.0/academic-skill-claude-plugin.zip) |

If ChatGPT reports **Expected a single plugin archive**, use the ChatGPT download above. GitHub’s **Source code** ZIP contains the whole project. [Package layouts](docs/Release.md#build-the-uploads)

**Build from source (optional).** With Python 3.10 or later, run these commands at the repository root. Building the three files uses only the standard library.

```sh
python tools/build.py
python tools/build.py --check
```

**Codex** users with Node.js and npm can install this checkout locally. Review the installer before running it.

```sh
npx skills@1.9.0 add . --skill academic-skill -a codex --copy -y
```

Open a new Codex session and select `$academic-skill`. Add `-g` for a user installation. Rerun the command to refresh a copy. For the default branch, replace `.` with `https://github.com/vestbytuva-ops/Academic-Skill`.

<details>
<summary>Other clients, marketplaces and update notices</summary>

Replace `codex` after `-a` with `claude-code`, `gemini-cli`, `opencode`, `cursor`, `github-copilot` or `kimi-code-cli`. A standalone Claude Code install uses `/academic-skill`. For eligible ChatGPT Work workspaces use the root manifest for GitHub import. See [client commands, manual loading and the academic-tools marketplace](docs/Compatibility.md).

With Python and permitted internet access, the [optional release check](skills/academic-skill/references/updates.md) can announce a newer stable version once per conversation. A successful check is cached for 24 hours. It sends no coursework or location and installs nothing. Set `ACADEMIC_SKILL_NO_UPDATE_CHECK=1` to opt out. Copies from before 5.0.0 need a manual update to gain this feature.

</details>

## Try it

Start with **Academic-Skill** and a task. Add your draft, syllabus or criteria if you have them. The [entry point](skills/academic-skill/SKILL.md) selects the relevant guidance.

| Goal | Example request |
| --- | --- |
| [Keep your voice](skills/academic-skill/references/personlig-stemme.md) | “Here are two reports I wrote and a teacher comment. Revise the introduction in my rhythm. Show one change that makes the claim more precise.” |
| [Copyedit only](skills/academic-skill/references/sprakvask.md) | “Fix the language only. Keep technical terms, quotes and uncertainty. Return just the paragraph.” |
| [Understand a chapter](skills/academic-skill/references/teaching.md) | “Explain the main idea in chapter 3 with an example. Then practise an oral exam with me. Ask one question at a time and wait.” |
| [Apply teacher feedback](skills/academic-skill/references/kritikk.md) | “Compare these two versions of my paragraph. What is clearer now? Give me one question to work on myself.” |
| [Justify an algorithm](skills/academic-skill/references/academic-programming.md) | “Here is my Java code. Find a failing case. Let me repair it before we discuss time and space complexity.” |

By default the work stays in the conversation. To carry an observation into another task, choose a [private local learning record](skills/academic-skill/references/learning-profile.md). Review the wording and scope before approving a change. The file is plain text. You can edit an entry, pause reuse or delete the record. All examples work without a profile.

### Stronger answers

> My draft says more students replied, so the study guide improved learning. The rubric asks me to interpret the evidence and weigh another explanation. What should I change?

**A possible revision** for this fictional pilot

> The response rate rose from 30/60 (50%) to 20/30 (about 67%), even though ten fewer students replied. July’s smaller invitation list explains how the rate could rise. Volunteers may also have been more motivated. To test learning, randomly assign the guide and compare both groups on the same quiz.

The [original claim](skills/academic-skill/assets/reasoning/pilot-before.md) confused response counts, rates and learning. The [revised draft](skills/academic-skill/assets/reasoning/pilot-after.md) separates them. The [rubric guide](skills/academic-skill/references/high-achievement.md) shows how to recheck the argument and adapt the method to literature, proof or a supplied international rubric. It makes no grade prediction.

### Deep research

> Should I take notes by hand if I have a conceptual quiz right after the lecture and no time to review? Check the original experiment, the replications and the strongest case against your advice.

The [worked answer](skills/academic-skill/assets/research/notes-report.md) follows eight rounds of research. One study favoured handwriting. A replication found **70% for handwriting and 74% for typing** on conceptual questions. The uncertainty was too large to recommend switching on that basis. Two reviews drew on at least six of the same experiments. One effect pointed in opposite directions in the original study and a review.

Ask **“Continue with the two reviews. Which experiments match all three conditions?”** The agent can pick up the [search trail](skills/academic-skill/assets/research/notes-ledger.json), check for contrary evidence and show what changed. Live research uses the authorized tools in your client. The local checks work offline.

[Follow the citations in both directions](skills/academic-skill/assets/research/notes-report.md#reproducible-index-follow-up-31-december-2026). Five Crossref and Europe PMC queries returned 18 records and added 14 leads. The conclusion stayed the same. You can replay the saved responses offline. Live queries require authorization and public search terms.

[How deep research works](skills/academic-skill/references/deep-research.md) · [Run the example](docs/Compatibility.md#inspect-a-deep-research-trail)

### Investigate a claim

> Does double speed always preserve comprehension? Find the experiment behind the news story, look for conflicting results and show which studies overlap.

The [worked search trail](skills/academic-skill/references/research-search.md) follows an experiment into a review and its public data. Row E24 records the immediate test. The slide above uses the delayed test. Keep the two outcomes separate. The local planner drafts Google, Scholar and PubMed queries offline. Running searches requires access to the actual service. Only record what you ran and read.

### Check a video citation

> Use the supplied seminar subtitles. When did the speaker address grades? Can we tell whether grades improved?

The [fictional English track](skills/academic-skill/assets/research/seminar.srt) repeats the sentence at 00:07.250 and 00:15.000. The [video guide](skills/academic-skill/references/video-research.md) shows how to isolate a passage and compare two editions. Use authorized local WebVTT or SubRip files. A caption match cannot verify the audio, speaker identity or on-screen chart. Keep private transcripts out of public searches.

### Present the result

> Give me a six-slide talk. Let the audience consider 53% before revealing the comparison. Keep the chart editable and include a static copy.

The [example plan](skills/academic-skill/assets/research/evidence-talk.json) produces a native chart, speaker notes, an excerpt and a linked reference. The default is static. [Morph or Fade](docs/Morph.md) can move attention to the comparison. Windows PowerPoint rendered the example. Check playback in your target client.

In a **fictional route study**, the same 24 people averaged 1.5 minutes less on B than on A. The routes differed in length. To test the effect of practice, match the routes for length and difficulty and vary practice before a common test.

<p align="center">
  <a href="docs/slides/slide-07.png"><img src="docs/slides/slide-07.png" width="740" alt="Two proposed tests. Match routes for length and difficulty, then vary practice before a common test." /></a>
</p>

[Editable static PPTX](docs/slides/route-study.pptx) · [Objects Morph](docs/slides/route-morph.pptx) · [Fade](docs/slides/route-fade.pptx) · [All nine previews and playback limits](docs/Slide-checks.md)

### Practise from the same evidence

> Ask one question about the [response counts](docs/slides/slide-06.png) and wait. If I get the fraction right, check why I chose that denominator.

The [practice example](docs/Practice.md) turns the same material into a worksheet, a separate worked key and four checked cards. One question stays unresolved. The optional review plan distinguishes independent attempts, help and untried questions. You choose what to save.

### Choose the right curriculum

> Please answer in English. I’m reviewing a Year 10 Norwegian assignment from spring 2026. My teacher asked me to compare two poems. Which Udir aim applied then, and what does my paragraph still need?

The skill uses the course, level, subject and school year you give it. A location you have already shared can help identify the system. Your programme takes priority. For example, a student in Oslo taking IB Biology needs the IB guide. If a detail changes the outcome, the skill can ask which province, board or programme applies. No address is needed.

| When you ask about | Where the skill starts |
| --- | --- |
| A national course in Norway | [Udir](skills/academic-skill/references/norsk-skole.md), with the subject code, pathway and dates checked |
| A Canadian course | The relevant province or territory, then the grade or course code |
| A GCSE or IB assessment | The board or programme, syllabus, assessment session and component |
| A university assignment | The module handbook, lecturer’s rubric and institutional rules |

The [directory](skills/academic-skill/assets/curriculum.json) includes 27 official starting points. The [Norwegian index](skills/academic-skill/assets/udir.json) links to 90 assessment sections across six subjects and eleven curriculum versions. The assignment date, stage and pathway determine which section to inspect. Verify the source before attributing a national requirement. For higher education, start with the module handbook and assignment criteria. [Curriculum guide](skills/academic-skill/references/curriculum.md)

### Use Devin for a coding task

> Prepare a Devin task to test the complete-pair calculation using synthetic data. Show me the brief without sending it.

Previewing a brief works offline without a token. To start a potentially billable session, review the repository, revision, task, checks and ACU limit first. The optional API integration uses `DEVIN_ORG_ID` and a secret `DEVIN_API_KEY` in the host environment. It can also check a session’s status. Keep student work and credentials out of the brief. [Example, setup and approval steps](skills/academic-skill/references/devin.md)

<details>
<summary>More prompts and a LaTeX preview</summary>

> Check “9 of 14 students got better grades” against the bundled report A1. What did the students report? Suggest a sentence the source supports.

> Use only the local DOI example to check B and C. Which record is the paper and which is the retraction notice?

> Two papers report on the same cohort. Compare the findings in a matrix with source locations and explain what attrition means for the comparison.

> Use the bundled `maalinger.csv` to show why the average change per participant differs from the difference between column means. If scores range from 0 to 10, could the full group have declined?

> Turn my findings into a six-slide PowerPoint with an editable chart, citations and speaker notes.

> Read my class diagram, check multiplicity at both ends and export the corrected model to draw.io.

> Academic-Skill, use only UML to explain this relationship.

[![An academic slide with an editable chart alongside a compiled LaTeX manuscript](assets/readme/workflows.webp)](assets/readme/workflows.webp)

The preview uses the bundled [PowerPoint plan](skills/academic-skill/assets/fagpresentasjon.json) and [LaTeX manuscript](skills/academic-skill/assets/latex/manuskript.tex). Both use fictional observations.

</details>

## What you can do

| Work | Use Academic Skill to |
| --- | --- |
| Study and write | Break down a rubric, practise one question at a time, and revise text while preserving your meaning and voice. [Learning and exams](skills/academic-skill/references/laering-og-eksamen.md) · [Writing](skills/academic-skill/references/skriving.md) |
| Screen and compare studies | Import Zotero CSL JSON, reconcile records, reports and studies, and explore conflicting findings. [Selection](skills/academic-skill/references/litteraturutvalg.md) · [Evidence matrix](skills/academic-skill/references/litteraturmatrise.md) |
| Analyse data | Inspect missing responses, calculate within-person changes or trace a theme back to interview excerpts. [Quantitative analysis](skills/academic-skill/references/kvantitativ-analyse.md) · [Qualitative analysis](skills/academic-skill/references/kvalitativ-analyse.md) |
| Check a manuscript | Compare citation keys, flag duplicate DOIs, track claims to specific passages and respond to reviewers. [References](skills/academic-skill/references/referanseliste.md) · [Evidence ledger](skills/academic-skill/references/forskningsarbeid.md) · [Reviewer response](skills/academic-skill/references/fagfellesvar.md) · [Final checks](skills/academic-skill/references/sluttkontroll.md) |
| Present | Build editable PowerPoint slides with charts, citations and notes. Add click-driven Fade and Wipe or use Morph to move a shared object. [Academic slides](skills/academic-skill/references/fagpresentasjon.md) · [Animation](skills/academic-skill/references/powerpoint-design.md) |
| Build documents | Generate Word, Excel and PDF reports from one data table, or compile a local LaTeX manuscript with BibTeX. [Data reports](skills/academic-skill/references/datarapporter.md) · [Print layout](skills/academic-skill/references/pdf-og-utskrift.md) · [LaTeX](skills/academic-skill/references/latex-manuskript.md) |
| Draw and model | Create pixel art, edit draw.io diagrams, and validate UML class relationships for PlantUML, Mermaid or draw.io. [Visual tools](skills/academic-skill/references/visuelle-arbeidsmater.md) · [UML](skills/academic-skill/references/uml-notasjon.md) |
| Code and build games | Simplify hardcoded values, produce a playable prototype and test a mechanic in a framework such as Pygame or Godot. [Readable code](skills/academic-skill/references/enkel-programmering.md) · [Game development](skills/academic-skill/references/spillutvikling/arbeidsflyt.md) |

The same [skill entry](skills/academic-skill/SKILL.md) reads the references for each task. The [client guide](docs/Compatibility.md) lists file-export requirements and options for text-only clients.

## Try the source checks offline

In [report A1](skills/academic-skill/assets/ordliste-A1.txt), 9 of 14 students said they had used the glossary in the past week. The excerpt says nothing about grades. The [passage check](skills/academic-skill/references/kildebelegg.md) can flag a change from 9 of 14 to 14 of 14. A reader still needs to check what was measured. With a searchable PDF you can also locate a quotation by physical page.

For [scans and complex tables](skills/academic-skill/references/kildebelegg.md), compare the selected region with the original page before counting it as evidence. In the [Windows trial](docs/Validation.md#visual-evidence-trial-31-december-2026), OCR changed a minus sign and text extraction interleaved two columns.

In the [DOI example](skills/academic-skill/references/doi-kontroll.md), B has a title mismatch and C is the notice about B. Try both checks with the [local commands](docs/Compatibility.md#try-the-research-commands-locally). Live Crossref and OpenAlex lookups require an explicit request.

## Review a submission and its references

Select the bibliography language separately from the citation style. [Nine locales](skills/academic-skill/references/referansestiler.md) are available, including French, German, Spanish and Portuguese. A Word bibliography can use A4 or Letter regardless of the language.

> Compare the draft and revision in `assets/innlevering` against the same requirements. Did four students really stop using the glossary?

The [submission check](skills/academic-skill/references/innleveringskontroll.md) counts 55 words in the draft and 94 in the revision. The draft points to the wrong table. The more important issue takes a reader to spot. Only eight of the original fourteen answered the follow-up. The totals cannot tell us which students changed their habits.

> Use the Markdown and CSL JSON files in `assets/referansestil`. Show me why 2024b comes before 2024a in the text and save the APA 7 references as a new Word file.

Try [APA 7, Cite Them Right Harvard, IEEE or Vancouver](skills/academic-skill/references/referansestiler.md). The [local examples](docs/Compatibility.md#review-a-submission-and-export-references) cover checking a draft, previewing citations and exporting an editable bibliography. Both packages include four styles from [Citation Style Language](https://citationstyles.org/) under [CC BY-SA 3.0](skills/academic-skill/assets/csl/ATTRIBUTION.md).

## From estimates to a figure

> Plot the differences between groups in an editable figure. Include the interval bounds and a short text alternative.

[![Fictional reading score differences. The largest estimate is 1.8 points at eight weeks with a 95% confidence interval from 0.9 to 3.4.](assets/readme/intervallfigur.svg)](assets/readme/intervallfigur.svg)

This Norwegian example uses [fictional estimates and interval bounds](skills/academic-skill/assets/intervallfigur.json). Set `language` to `en` and supply English labels for an English plot. [Build and check an editable SVG](skills/academic-skill/references/forskningsfigurer.md)

## What the tests show

[Download the blank Norwegian reviewer form](docs/review-form.nb.pdf) to assess the eight anonymized pairs before reading the results.

In a [blind comparison of 6.0](docs/Blind-review.md), both versions met **31 of 32 criteria on eight fictional tasks**. The new version asked a more diagnostic oral question. The earlier version made source visibility clearer on both branches of a presentation plan. A model rated the responses. The exercise did not measure student learning.

Two Windows Codex sessions answered the same 12 tasks, one with the skill and one without. Both met **31 of 31 reviewed criteria**. This trial found no score advantage. It exposed a report bug involving missing values and a checker that missed a valid spreadsheet formula. Both were fixed. [Read the answers, scoring limits and client coverage](docs/Outcomes.md).

## Build and validate

Use Python 3.10+ in a project environment. Install Pandoc with citeproc for the full set of conversion and citation tests.

~~~sh
python -m pip install -r requirements-dev.txt
python tools/build.py
python -m unittest discover -s tests
python tools/build.py --check
~~~

The two upload ZIPs appear in `dist/`. After reviewing the pinned npm installer, run `python tools/smoke_install.py` to test project and user installation for seven CLI clients. [Release packages](docs/Release.md) · [Validation record](docs/Validation.md) · [Source credits](docs/Kilderegister.md)
