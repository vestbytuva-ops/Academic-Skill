# Reasoning against assessment criteria

Use this for ambitious work, deeper analysis, top-band requests and feedback against a rubric in any language. Interpret "6", "A", "excellent" or "distinction" in the actual assessment context. A request for high quality alone supplies no marking scheme. A short, sound answer can be the strongest response.

## Work backwards from the task

Read [the brief](oppgaveforstaelse.md) and any supplied marking guidance. Keep the command word, object of study, level, audience, format, source limits and permitted assistance in view. A request to compare two poems needs a relationship between them. Two separate commentaries may miss the task even when both are accurate.

For each criterion that affects the answer, decide **what the reader must be able to see**. Locate that evidence in the draft or plan how to supply it. For example, “assess the policy’s effectiveness” might require a defined outcome, a credible counterfactual and a decision that reflects uncertainty. Those are possible demonstrations until the course specifies them. Preserve any actual weightings, mandatory minima and alternative routes to credit.

Separate the teacher’s wording, [applicable official requirements](curriculum.md) and your own recommendations. Cite the exact official version when it matters. If requirements conflict or are missing, identify the consequence. Continue with defensible work. Never fill a gap with a made-up threshold, national rubric or promised mark.

## Choose the intellectual work the subject requires

| Task | A strong move | A test of the answer |
| --- | --- | --- |
| Analyse or compare | Make a defensible interpretation. Examine a specific choice in each work and explain how that difference shapes meaning. | Would the claim still read the same if you swapped the examples? If so, explain what is distinctive. |
| Explain | Connect the correct terms through a mechanism, causal sequence or relationship. Specify the conditions that make it work. | Can it explain a changed case, a boundary or an exception? |
| Discuss or evaluate | Use a relevant criterion, the strongest support and a credible competing explanation. Weigh them using design, source quality or explanatory power. | What observation would favour the alternative? How far can you generalize? |
| Calculate, prove or design | State the domain or assumptions. Justify each non-obvious transformation, carry units, and check candidates against the original conditions. | Try an independent calculation, boundary case, substitution or counterexample. Checking a few examples alone cannot prove a universal claim. |
| Create or present | Translate the brief into visible choices. Let a comparison, diagram, scene or example carry the key idea and preserve its source. | Can the audience recover the argument, limits and units from a still frame or accessible equivalent? |

Choose only the relevant moves. A direct proof needs no artificial debate. When a result is well established, give an appropriate limitation without inventing a rival of equal weight.

## Make the connection explicit

- Start from the conclusion at stake. Choose the most diagnostic quotation, example, observation or worked step. Explain **why** this evidence supports the interpretation, when it would fail and why the distinction matters to the question.
- Check [source passages](kildebelegg.md), terminology, quantities, direction of comparisons, denominators, dates and units. Label inference, calculation and translation. Trace a disputed detail to its source with [deep research](deep-research.md) only when permitted. If evidence is missing, narrow the claim or identify exactly what would settle it.
- Where more than one reading survives, give the strongest reasonable alternative a fair test. Identify the discriminating evidence and explain which conclusion it warrants. Avoid ending with a list of possibilities when the evidence supports a decision.

## Improve the weakest important link

Compare the draft with the observable requirements. Prioritize mistakes that would change the result before style. Rework the affected passage, then verify it again against the original data or text. Check whether the repair changes the conclusion, introduction, figures or references. Finish with the relevant parts of the [final review](sluttkontroll.md).

If the learner requests a weighted score from a partial draft, use the [rubric subtotal check](kritikk.md#check-a-weighted-subtotal) and keep unreviewed criteria open. Return what the learner asked for. A finished answer should usually read naturally without a marking table. In [feedback](kritikk.md), locate the student's actual wording, name the criterion, explain the gap and suggest one actionable revision. Clearly mark your own example. Retain the learner's voice, observe the course's AI rules, and distinguish permitted help from misrepresenting authorship.

When a learner has supplied an observation and must write their own interpretation, leave its meaning open. If one coaching question is allowed, elicit both the reading and its basis in the learner's words. “What do you make of this scene, and which detail led you there?” Asking how to justify an interpretation can elicit a method alone. If the learner already gave a reading, ask only for the missing support.

In [practice](laering-og-eksamen.md), invite an independent attempt, give the smallest useful hint, then wait. Increase support only as needed. Check transfer with a changed example after the learner has responded. Match the language, notation and reading level requested, independently of the school system.

## Optional local review

Use the existing [submission checker](innleveringskontroll.md) with a local requirements file when you need an audit trail. A criterion can include a `basis` object with `origin` (`teacher`, `official` or `advice`), a source `locator` for teacher or official requirements, and an `observable` description of the evidence to look for. With this option, a judgment of `met` or `partial` requires an exact draft `quote`, its `location` and the reader's `reason`. The checker can detect missing information or a moved passage. A reader still needs to assess the argument and confirm who set the requirement. No mark is calculated.

Where a criterion depends on several passages, use `basis.requires` to select only the relevant roles from `claim`, `evidence`, `reasoning`, `alternative`, `limitation`, `condition`, `verification` and `judgment`. Each item in the criterion's `steps` gives a `role`, a `location` and an exact `quote` from the draft. The report identifies missing or stale links by role. Repeating a quotation cannot fill a different role automatically. A reader can use the same passage for two roles when it genuinely performs both.

For two versions, run `python -S scripts/sjekk_innlevering.py current.md --requirements current.json --previous earlier.md earlier.json`. Both drafts are compared with their own checklists. Keep criterion IDs stable. A changed requirement is flagged separately. `review_again` means a judgment, anchor or action changed, even when the status stayed the same. Re-read the affected passage before claiming improvement. Use `--complete` only if both versions cover the entire relevant submission.

## Worked example in social science

A fictional school emailed a new study guide in July. In June, 30 of 60 invited students replied to a survey. In July, 20 of 30 invited volunteers replied. The task asks whether learning improved. The teacher wants a distinction between outcome, count and rate, then a competing explanation and a test.

The [first draft](../assets/reasoning/pilot-before.md) claims more replies and better learning. In the [revision](../assets/reasoning/pilot-after.md) the number of replies actually falls. The rate rises because the invitation count halved while the response count fell by only a third. Participation cannot establish learning. Selection into July's group also weakens a causal comparison. The proposed quiz changes what is measured and random allocation addresses self-selection between groups.

Compare the [first assessment](../assets/reasoning/pilot-before.json) with the [second](../assets/reasoning/pilot-after.json). Their judgments are examples of a reader's interpretation. To check all cited passages locally, run this from the skill directory.

```sh
python -S scripts/sjekk_innlevering.py assets/reasoning/pilot-after.md --requirements assets/reasoning/pilot-after.json --previous assets/reasoning/pilot-before.md assets/reasoning/pilot-before.json --complete
```

## Three more ways the revision can earn its space

### Comparative literature

Use only two fictional lines. A says “I locked the gate before she asked.” B says “The gate was locked before I asked.” The reader wants a comparison of power supported by language.

**Long but weak.** “The two quotes both draw on the highly significant and very powerful symbol of the gate. Gates can be open or closed and can have many meanings in our society. Both writers cleverly use this deep symbol to create an interesting effect on the reader and to convey a theme of power.”

**More precise.** “A’s ‘I locked’ gives the speaker control. B’s passive ‘was locked’ hides who acted, leaving ‘I’ as the person who must ask. In both lines ‘before’ makes the request too late.”

This earns the comparison through a shared detail and a grammatical contrast. The passive leaves the actor unnamed. It cannot establish a motive by itself. Another reading could emphasize the speakers' different access to information. Ask which words favour power over ignorance in the wider passage if it is available.

### Mathematics

Solve √(x + 6) = x over the reals. The teacher wants a justified solution and a check.

**Incomplete.** “Squaring gives x² − x − 6 = 0, so x = 3 or −2.”

**Revised.** “The square root is nonnegative, so x ≥ 0. On this domain squaring both sides preserves the equation. We obtain (x − 3)(x + 2) = 0. The candidate −2 violates the domain. At x = 3, √9 = 3. Thus 3 is the only real solution.”

The domain turns a potentially one-way implication into an equivalence. The factorization covers both candidates. Substitution checks the retained one. A graph can suggest a crossing but would still need a uniqueness argument.

### An international class with its own rubric

A student at an international school in Spain wants feedback in French on a geography field study. The teacher asks for a quantified comparison, a limitation and a justified improvement. Two groups counted bicycles at a bridge for 10 minutes each. They recorded 12 on Monday at 08:00 and 18 on Wednesday at 17:00.

**Student draft.** « Il y a plus de vélos le soir. »

**Illustrative alternative.** « En dix minutes, nous avons compté 18 vélos le mercredi à 17 h contre 12 le lundi à 8 h, soit 50 % de plus. Le jour change aussi. Pour isoler l’effet de l’heure, comptons au même pont le matin et le soir, les mêmes jours, pendant plusieurs semaines. »

The relative increase uses 12 as its denominator. The revision bounds the inference to the two counts, identifies the confounded day and pairs future observations. Weather and other differences could remain. The supplied criteria are enough. Neither the location nor the response language establishes an exam board or grade scale.
