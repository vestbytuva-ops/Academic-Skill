# Interviews and qualitative analysis

Start with the requested outcome. An interview guide, codebook and results section answer different needs. Use the user's method and assessment criteria. When the method is open, propose a choice that fits the question and make the interpretive steps visible.

## Plan an interview

1. Define the phenomenon, setting and experiences the question needs. Explain who could speak to it and which perspectives may be absent. Consider how the interviewer's relationship to participants affects answers.
2. Ask an open question about a concrete event. Elicit what happened before requesting an interpretation. Allow the participant to disagree with the assumption. Pilot the guide and record revisions.
3. Check the project's consent, recording, access and retention arrangements. If approval is unknown, identify the decision still needed. Never claim consent or ethics approval without evidence.

| Purpose | Question for a fictional study of academic reading |
| --- | --- |
| Begin without assuming glossary use | “Tell me about the last unfamiliar term you met while reading.” |
| Elicit an action | “What did you do next?” |
| Look for variation | “Can you remember a time you handled a term differently?” |
| Close | “Is there anything important about your reading that I haven't asked?” |

Avoid “How much did the glossary help you?” It assumes both use and benefit.

## Protect participants and trace interpretations

Use only necessary, permitted excerpts. Replace direct identifiers with local codes, then check combinations of role, place and event for reidentification. A code alone does not make a passage anonymous. Keep the reidentification key outside the working files. Do not search interview quotations on the web. Paraphrase clearly or omit identifying detail in the deliverable when an exact quote could disclose someone.

- **Read in context.** Record who speaks, the question prompting a reply and the location in the material. Distinguish interviewer's wording from participant speech. Mark edits, omissions and unclear speech.
- **Code visible material.** Choose a meaningful unit, name the code and explain why it fits. Distinguish theory-led codes from those developed in the material. One passage can carry multiple meanings.
- **Test the interpretation.** Compare within and across interviews. Seek a case that challenges the proposed theme and show how it changes the interpretation. Record how the interviewer's position or question might have shaped a response.
- **Check quality in a way that fits the method.** For codebook-based analysis, specify each code's inclusion and exclusion rules, test it on a shared excerpt and revisit earlier coding after revisions. In reflexive thematic analysis, different readings can refine interpretation. Calculate agreement only if the method and independent coding justify it.

## Work through a counterexample

These are the complete **fictional** excerpts for this exercise. The interviewer asked what the participants did when they met unfamiliar words.

| Location | Original excerpt | Initial code |
| --- | --- | --- |
| P1, line 2 | “I looked the word up immediately. Otherwise I lost the thread.” | Looked up a term to maintain comprehension |
| P2, line 4 | “I underlined it and kept reading. Looking it up breaks the flow.” | Deferred lookup to maintain reading flow |
| P3, line 6 | “We had to submit five words. I chose the shortest ones.” | Selected terms to meet an assignment requirement |

The first proposal, “looking up words helps reading flow”, meets a counterexample in P2. A narrower theme is **different strategies for maintaining the thread of reading**. P1 and P2 report a shared concern and opposite actions. P3 suggests a further question about assignment requirements. These excerpts do not establish an effect on reading comprehension, how common either strategy was or whether enough interviews have been collected.

For a requested results paragraph, present the interpretation with passage locations and relevant variation. Distinguish the number of quotations from the number of participants. Do not infer prevalence, saturation or learning effects from selected excerpts. For mixed methods, compare the interpretation to [quantitative evidence](kvantitativ-analyse.md) at the correct level and include discordant findings.

## Check locations in a local transcript

Copy the [fictional transcript](../assets/research/qualitative-transcript.txt) and [ledger](../assets/research/qualitative-ledger.json) to a private project directory. Both are training materials with no real participants. Use the existing [research ledger checker](../scripts/sjekk_forskningslogg.py) from this skill directory. Pass the files explicitly.

~~~sh
python -X utf8 scripts/sjekk_forskningslogg.py assets/research/qualitative-ledger.json --source P1 assets/research/qualitative-transcript.txt --source P2 assets/research/qualitative-transcript.txt --source P3 assets/research/qualitative-transcript.txt --json
~~~

An evidence entry can specify `page` as the one-based physical page and `lines` as an inclusive pair such as `[2, 2]`. Lines count from the start of that page in the bound UTF-8 text or Markdown file. The checker verifies that the quote occurs within that range and flags `wrong_lines` if it appears elsewhere on the cited page. Form feeds mark separate pages. Keep the exact quote in its original language and verify the surrounding dialogue yourself. A text match confirms location, not the speaker's identity, quality of transcription or validity of the theme. For PDFs or scans, inspect the original page instead of assigning transcript line numbers to extracted text.

If the transcript format uses standalone numbered speaker labels, set `"numbered_speaker_labels": true` on that source in the ledger. This treats lines such as “Participant 2”, “Speaker 3”, “Interviewer 1”, “Respondent 4” and “P2” as separate from the following speech. Confirm the convention first. By default, a line ending in “participant 2” followed by “500 kroner” may be a wrapped amount of 2 500 kroner. The checker flags a quotation of just “500 kroner” for review.

If evidence comes only from a selected excerpt, make its scope explicit. The [source guide](kildebelegg.md) explains how to record passage checks. Never send private interview material to external tools without the user's permission.
