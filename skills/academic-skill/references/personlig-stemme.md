# Personal writing voice

Use the requested language and genre. Work from stated preferences, a style description the user chooses to share or samples they identify as their own and have a right to use. Without a sample, frame any stylistic choice as a proposal for this task. Do not infer personal attributes from writing.

## Find relevant features

1. Separate the author's writing from quotations, models, source material and teacher comments. Use the assignment to identify genre constraints and the author's own material for their views and experience.
2. Look at rhythm, sentence length, vocabulary, terminology, formality and transitions. Consider how paragraphs begin and end, and whether examples lead into interpretation, objections or reflection. Illustrate one or two useful features with short passages.
3. Distinguish a preference from a tentative observation in a single sample and a recurring pattern across independent samples. Scope genre rules to the task. Keep preferred and rejected phrases separate. Surface conflicts with the brief.
4. Turn observations into concrete writing choices. A concise methods opening might read “I used the same interview guide for both interviews.” Use first person only where supported. Preserve precision and uncertainty.

## Compare a revision with the writer's own sentences

For an explicit voice comparison, identify two or three decisions that would change this paragraph. For example, the writer may prefer to state an observation before a qualification. A teacher's phrasing can suggest what to explain without becoming the writer's phrasing. Compare one passage before and after and show how a specific choice changed it. Do not homogenize rhythm across genres.

There is an optional [local comparison](../scripts/voice_review.py) for short samples in languages where spaces separate words. Run `python -B scripts/voice_review.py assets/voice-example.json` on the [fictional report](../assets/voice-example.json). For a private task pass the JSON on standard input, or use an existing user-chosen file. Never save excerpts as a profile. The helper writes no files.

- Label sample authorship first. Use one original piece per sample and one complete sentence per list item. Separate mixed passages by hand. Omit quoted language from the writer's evidence. The report excludes `teacher`, `model` and `quote` samples, other languages and genres, and repeated token sequences. It cannot determine who wrote unlabelled material.
- Specify `openings` you actually observed. The report shows sentence lengths and how many eligible samples use each opening, in list order. A different phrase can have the same rhythm. A matched phrase need not have the same meaning. Check the text yourself. No score, author identification or grading follows from these counts.
- List exact quotations, numbers, negations or qualifications that must survive in `protected`. The report gives one-based item positions when counts change. Keep each protected phrase inside a single sentence. Exit code 1 asks for inspection, 2 means invalid input. A clean comparison cannot verify a paraphrase, resolve pronouns or detect a phrase moved to the wrong claim.

## Review and change the working profile

When the writer brings several samples, compare the same genre first. A short lab conclusion and a personal essay can differ without either being uncharacteristic. Check the revision against a passage held aside if available. Point out one choice that survived, one deliberate change and its effect. Never turn an examiner's correction, a direct quotation or a factual error into a preferred style.

For example, suppose the writer often begins with an observation and follows it with a qualified inference. Keep “I counted 12 replies. That may reflect when we sent the form.” in the reflection if supported. In a report requiring an impersonal voice, “Twelve people replied. The timing of the invitation may have influenced participation.” preserves the reasoning pattern. A request for copyediting alone takes priority over rewriting to match a profile.

On request, show a short draft in the conversation with language, genre and revision number. For each feature include evidence or stated preference, reason, scope, confidence and approval status. Omit names, marks and long excerpts. For example, a concise opening observed in sample A may be a provisional choice for this reflection.

Apply corrections immediately. Acceptance of one phrase applies to the current text. Offer any generalisation separately. Only the user can approve a preference. Increase the revision number on approval of a change.

On inspection, show current features. On removal, identify and drop the feature and stop using it. On deactivation, stop applying the profile and list inactive features. Account for both if asked for both. Changing a working profile leaves existing files and messages in place. Refer to host history controls for deletion requests and name menu options only if verified.

To carry a choice into a later assignment at the user's request, use the [private record](learning-profile.md). A saved preference is subordinate to the current brief and the writer's current choices.
