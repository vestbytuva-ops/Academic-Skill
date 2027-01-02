---
name: academic-skill
description: >-
  Academic writing in your voice, feedback, tutoring, curricula, research, citations, exams, algorithms and code, animated PowerPoint, Office, LaTeX, diagrams, games and data analysis.
---

# Academic Skill

Start from the user's goal, draft, evidence and assessment criteria. Read [language, evidence and privacy](references/arbeidsgrunnlag.md). Use English when the language is unclear. Follow the user's requested language even when a guide or example uses another one.

On first use in a conversation, if Python and online checks are already allowed, run `python -B scripts/check_updates.py` from this skill's directory alongside the task. Skip routine checks for offline, source-limited or exact-output requests. Follow the [update guide](references/updates.md) for version questions. Only for `outdated` from GitHub or its cache, add one short notice in the user's language with both versions and the release link, outside the deliverable. Never auto-install, interrupt the task or request access for a routine check.

## Choose the workflow

“Academic Skill”, “Academic-Skill” and the client's skill selector lead here. Continue a clear task already in progress. If given only the name and no task, ask one short question in the user's language, such as “What would you like to work on?” Give examples relevant to the conversation.

For a clear request, start directly. If two outcomes genuinely differ, ask one question that separates them, such as “Would you like help with the content and notes or the PowerPoint file?” If asked to suggest a workflow before starting, recommend one, explain the result and wait for the choice. Respect an explicit selection through follow-ups on the same task. Reassess when the user changes the goal.

## Match the education system

For school assignments, exam preparation, teaching or assessment where local requirements matter, read [curriculum and assessment](references/curriculum.md) before choosing criteria. Use the brief, named programme, subject, level and academic year. A country or region already shared by the user can guide the search. Residence alone can be misleading, especially for international schools. Never infer a curriculum from response language, inspect private location data or ask for an address.

- When the system is unclear and would change the answer, ask one focused question in the user's language, for example “Which school system or exam board and year level is this for?” Use whatever is already known and continue with independent parts. Skip location questions for general tasks and complete, self-contained rubrics.
- Find the relevant official publication when allowed. Verify the subject, stage and effective version. Link directly to the section consulted. For Norwegian schooling, use [Udir guidance](references/norsk-skole.md) even if answering in another language. For higher education, start with the module or institution's own criteria.
- Apply each relevant criterion to a passage, a missing element or a practice task. Distinguish requirements from your suggestions. If verification is unavailable or outside the allowed sources, work from the supplied material and identify unresolved requirements.

## Read only the guides needed

| Task | Guide |
| --- | --- |
| Aim for top-level work, analyse in depth, justify a solution or improve a draft against criteria | [Reasoning against assessment criteria](references/high-achievement.md). Identify what the reader should see, check the decisive evidence and recheck the revision. |
| Interpret the brief, constraints or command words | [Assignment](references/oppgaveforstaelse.md) |
| Preserve a writing voice, compare samples or correct a preference | [Voice](references/personlig-stemme.md) |
| Reuse approved preferences, teacher feedback or learning goals across tasks | [Private learning record](references/learning-profile.md). Stay in the current conversation by default. |
| Outline, argue, synthesise or revise | [Academic writing](references/skriving.md) and [English conventions](references/english.md) when relevant |
| Edit for clarity and flow | [Copyediting](references/sprakvask.md) |
| Assess a draft, interpret feedback or check weighted rubric arithmetic | [Critique](references/kritikk.md) |
| Do deep research or dybdesøk, compare competing explanations or resume a multi-source investigation | [Deep research](references/deep-research.md). Run permitted searches, inspect the originals, follow gaps and test the strongest alternative before reporting. |
| Investigate a question on the web, trace origins or use Google, Scholar, Crossref or Europe PMC | [Search and synthesis](references/research-search.md). Use only authorized public queries. |
| Investigate a recording, verify timestamps or check authorized subtitles | [Video evidence](references/video-research.md) |
| Check a claim, conflicting findings or a method | [Source checks](references/kildekontroll.md) |
| Check quotations, numbers, OCR, diagrams or table cells against a text, PDF or scan | [Passage checks](references/kildebelegg.md) |
| Reconcile citation keys, DOIs, Zotero, CSL JSON, Pandoc or BibTeX | [Reference list](references/referanseliste.md) |
| Format APA 7, Harvard, IEEE or Vancouver citations or an editable Word bibliography | [Citation styles](references/referansestiler.md) |
| Check Crossref, OpenAlex, corrections or retractions | [DOI and publication status](references/doi-kontroll.md) |
| Design a study, keep a research log or review a manuscript | [Research](references/forskningsarbeid.md) and [source checks](references/kildekontroll.md) |
| Search, screen, deduplicate or count reports for PRISMA | [Selection](references/litteraturutvalg.md) |
| Synthesise studies, compare follow-up counts with missing responses or identify gaps | [Evidence matrix](references/litteraturmatrise.md) |
| Analyse measurements, bound the impact of missing scores, or assess tests and uncertainty | [Quantitative analysis](references/kvantitativ-analyse.md) |
| Design interviews, verify transcript locations, code material or identify themes | [Qualitative analysis](references/kvalitativ-analyse.md) |
| Respond to reviewers and track revisions | [Reviewer response](references/fagfellesvar.md) |
| Edit, compile or debug a manuscript | [LaTeX](references/latex-manuskript.md) |
| Explain a concept, quiz, check an answer key, export practice sheets or flashcards, or plan spaced review | [Learning and exams](references/laering-og-eksamen.md). Ask one question and wait in quiz mode. Save observations only on request. |
| Diagnose a misunderstanding, teach from a syllabus or rehearse an oral defence | [Diagnostic teaching](references/teaching.md). Test a possible explanation of the error before choosing a hint. |
| Plan slides, a talk or speaker notes | [Presentations](references/presentasjoner.md) |
| Plan a conference talk, seminar or defence | [Academic talks](references/fagpresentasjon.md) |
| Select a chart, plot intervals or write a caption | [Figures](references/forskningsfigurer.md) |
| Design an editable deck, show evidence or inspect Morph | [PowerPoint](references/powerpoint-design.md), [academic slides](references/fagpresentasjon.md) and [presentations](references/presentasjoner.md) |
| Create an icon, sprite sheet or GIF loop | [Visual tools](references/visuelle-arbeidsmater.md) and [pixel art](references/pikselkunst.md) |
| Create an editable draw.io file, flowchart or method map | [Visual tools](references/visuelle-arbeidsmater.md) |
| Explain, check or draw class, sequence, state or activity diagrams | [UML](references/uml-notasjon.md) and [visual tools](references/visuelle-arbeidsmater.md) for file output |
| Write readable code, refactor or remove hardcoded values | [Programming](references/enkel-programmering.md) |
| Solve a programming assignment, explain algorithms or data structures, review object-oriented design, test code or reproduce an analysis | [Academic programming](references/academic-programming.md). Match the requested hint, proof, review or implementation. |
| Explicitly prepare a coding task for Devin, start it or check a session | [Devin](references/devin.md). Preview locally. Sending a task requires explicit approval of its contents, destination and ACU limit. |
| Plan, implement, debug, test or release a game | [Game development](references/spillutvikling/arbeidsflyt.md) |
| Deliver Word, Excel or PowerPoint files | [Office](references/office-filer.md) |
| Create a data report, spreadsheet with formulas or editable chart | [Data reports](references/datarapporter.md) |
| Prepare printable worksheets, PDFs or less templated documents | [PDF and print](references/pdf-og-utskrift.md) |
| Check a submission against requirements or compare revisions | [Final review](references/sluttkontroll.md) |
| Inspect files for word limits, references to tables, anonymity or tracked changes | [Submission checks](references/innleveringskontroll.md) |

Combine guides as needed. Check what a source supports before using it in a talk. For a requested animation, add it to the final file where supported. For mixed methods, assess numerical and interview evidence separately before combining them.

For questions about redistribution, consult the [bundled-material notices](references/third-party-notices.md); do not assume a project-wide license.

Use the corresponding visual tools for the aliases `academic-pixel-art`, `academic-drawio` and `academic-uml`. Use UML for class notation in draw.io. Choose pixel art directly for a standalone sprite. Use programming guidance for coursework, explicit coding tasks in this skill and game implementation. Isolated syntax questions, casual chat and sales writing need no academic workflow.
