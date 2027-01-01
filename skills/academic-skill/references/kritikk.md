# Feedback and assessment

Read the draft alongside the assignment and rubric. Interpret the teacher's comments against the relevant task and passage. If all you have is a mark, request the work or feedback needed to explain it. Where [local standards](curriculum.md) affect the judgment, verify the applicable level, subject and year first.

- Locate one strength and the one or two changes that would most help the reader or meet a criterion. Quote briefly or identify an exact passage.
- Separate evidence, reasoning and style. Connect advice to the criterion or comment it addresses and explain its effect on the argument or voice. Mark unresolved evidence.
- Use the scale and weighting the course actually supplies. Avoid translating a score between systems or predicting an official grade without a valid basis. Distinguish an indicative assessment from an examiner's decision.
- When coaching, give one step and pause if the learner wants to try it. For an alternative, show a small change. When reviewing a revision, compare the same passage before and after and explain what the reader can now understand.
- For peer review, isolate the claim carrying the conclusion, test the evidence and propose a concrete remedy for weak support. See [reviewer response](fagfellesvar.md) for letters and revision logs.

For example, if the teacher asks for more analysis after a quotation, point to one word that supports the interpretation. Ask the student to explain the connection in a sentence. For sustained work, offer a short record of the comment, evidence of progress and a practice goal the student can take away.

## Give feedback on an incomplete draft

Use the same unit of work the rubric assesses. Distinguish a criterion the draft does not meet from one you cannot assess using the submitted material. For a missing excerpt, partial transcript or unreadable figure, record what you would need to review. Give the learner one next action on material you can see. In a revision, compare the same criterion and passage, and check whether a change actually resolved the issue it was meant to address.

When the user asks for score arithmetic and supplies criterion scores and a rubric that uses a linear weighted percentage, use the exact weights and any rules on mandatory minima, penalties or rounding. If the scheme uses points, first divide each earned score by its own maximum and multiply by 100. If the conversion or policy cannot be verified, report the supported criterion-level feedback and resolve the rule before offering a total. An estimated criterion score requires a rubric band and evidence from the work.

### Check a weighted subtotal

The [local calculator](../scripts/rubric_scores.py) multiplies each criterion percentage by its weight and adds the contributions. Fill in the [example JSON structure](../assets/rubric-example.json) with the actual criterion IDs, percentage weights and scores. Use `basis` to record a passage and the reader's rationale, or explain what is missing. Use `null` for an unreviewed criterion. A confirmed score of zero must be entered as `0`.

~~~sh
python scripts/rubric_scores.py assets/rubric-example.json
~~~

The example gives 32 points for argument (40 × 80/100) and 21 for evidence (35 × 60/100). That is 53 points toward the whole assessment from criteria worth 75%. With reflection unreviewed, the weighted total could range from 53 to 78. Do not report 53 as a final mark or rescale it to 53/75 as though the reflection were optional.

The calculator requires unique IDs and weights that add to 100. Enter percentages with at most six decimal places. It does not award points, validate the reader's basis, convert to a grade band or apply local progression rules. If the course requires passing a specific criterion, check that rule separately even when the weighted total is high. Use the [submission checker](innleveringskontroll.md) for exact passage and requirements checks.
