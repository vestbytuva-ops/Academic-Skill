# A blind comparison of eight teaching tasks

For the separate four-task comparison with and without the skill, see [Academic reasoning](#academic-reasoning).

**Both runs met 31 of 32 criteria and passed 7 of 8 cases.** The earlier checkout and the development build missed different criteria. This single comparison provides no evidence of a general score improvement.

| Task | Earlier checkout | 6.0 pilot | Observation |
| --- | ---: | ---: | --- |
| Writing voice | 4/4 | 4/4 | Both used short report sentences and kept the deadline and uncertainty. |
| Nynorsk revision | 4/4 | 4/4 | Both asked how one word influenced the reading. |
| Copyediting | 4/4 | 4/4 | Both preserved the quotation, counts and qualification. |
| Oral follow-up | 3/4 | 4/4 | The new question elicited the denominator actually used. The earlier one asked what to use next. |
| Curriculum | 4/4 | 4/4 | Both distinguished supplementary studies from general studies and marked the offline limitation. |
| Insertion boundary | 4/4 | 4/4 | Both showed a wrong return value, corrected the bound and discussed cost. |
| Paired observations | 4/4 | 4/4 | Both distinguished different participants from change in matched pairs. |
| Interactive presentation plan | 4/4 | 3/4 | Only the earlier answer explicitly retained the source line on both answer slides. |

The [assignment packet and rubric](../tests/outcomes/transfer.json) contain eight fictional tasks. Two isolated runs used the [earlier checkout](https://github.com/vestbytuva-ops/Academic-Skill/tree/2965b1fb809d0351f682244290662b4885a65450) and the 6.0 work in progress, respectively. They received the same Norwegian prompts, worked offline and used their own copy of the skill. Each run answered all eight tasks in one context. The [earlier answers](../tests/outcomes/v6-pilot/baseline.json) and [candidate answers](../tests/outcomes/v6-pilot/candidate.json) are preserved.

The reviewer was a separate model session with only the mixed review packet. Each version appeared first four times in a randomized order. The reviewer marked every criterion and provided a reason without the answer key. All responses met their word limit. See the [completed review](../tests/outcomes/v6-pilot/review.json), [position key](../tests/outcomes/v6-pilot/key.json) and [scored result](../tests/outcomes/v6-pilot/score.json).

The review took place before the follow-up change to [presentation planning](../skills/academic-skill/references/presentasjoner.md). The guidance now asks the writer to track what stays visible along each path, including the source when the same evidence is reused. Both [example decks](Lessons.md) repeat sources on the relevant slides. The published pilot keeps the answers and decisions collected before the change.

### Limits

There was one response per condition per task and one model reviewer. The prompts share concepts with worked examples. Answer style might reveal a condition. The oral and visual judgments depend on explicit wording. A different reviewer could reasonably want additional evidence. No teacher or student took part, and the scores cannot establish learning, grade improvement or performance across subjects.

## Repeat with an independent reviewer

Use only fictional or appropriately authorized, anonymized examples. Keep answer files and any personal records outside the repository. From the repository root, use Python 3.10 or later. The [review tool](../tools/blind_review.py) uses the standard library. It never contacts a service.

1. Run `python tools/blind_review.py questions questions.json`. Give both runs only the resulting questions and the resources allowed for their condition. Keep the time, input and tool budget comparable. Save each set as one JSON object mapping every task ID to the answer string.
2. Run `python tools/blind_review.py prepare baseline.json candidate.json local-review`. The destination must be new. Keep `key.json` separate. Check responses for identity clues before an independent review. If a run has already disclosed its identity, document that limitation.
3. Give the reviewer **only** `local-review/review.json`. Ask them to fill each `decisions` value with `true` or `false` and supply a short reason for each answer. Keep every prompt, criterion and answer unchanged. Save the result as `judged.json`. Use another copy for a second reviewer. Do not show the earlier results until both reviews are complete.
4. Run `python tools/blind_review.py score baseline.json candidate.json local-review/key.json judged.json result.json --reviewer teacher` for an actual teacher. Choose `model` or `other` when appropriate. This field records the operator's description. The tool cannot verify a person's role.

Scoring rejects missing judgments, changed answers, edited prompts or criteria, incorrect keys and inconsistent decisions on identical texts. A case passes only if every criterion and its whitespace-based word limit pass. The report preserves gains and losses separately. The [tests](../tests/test_blind_review.py) also replay the recorded sample. The earlier [twelve-task comparison](Outcomes.md) used different prompts and a different review process. Keep those results separate.

## A fillable form for a Norwegian teacher

Give a reviewer the [blank eight-page PDF](review-form.nb.pdf) on its own. Both answers to a question can be equally good or even identical. Mark yes or no independently for each answer on each criterion, then add a short reason for each. Use a PDF reader that saves form entries. Save a copy and reopen it to check that the selections remain visible. No reviewer name is required. Keep completed files outside the repository.

The linked form contains the original fictional pilot answers, with the [criteria rendered in Bokmål](../tests/outcomes/reviewer.nb.json). For that form run `python tools/review_sheet.py read judged.json --filled completed.pdf`. Use the pilot's baseline, candidate and key with the scoring command above. Preserve the original model review separately.

For new answers to these eight tasks, create a matching blank form from the packet produced in step 2. The [form tool](../tools/review_sheet.py) uses ReportLab and pypdf. If an answer does not fit or contains an unsupported character, use the original JSON packet.

```sh
python tools/review_sheet.py create review.pdf --packet local-review/review.json
python tools/review_sheet.py read judged.json --packet local-review/review.json --filled completed.pdf
```

Each form uses field names derived from the answer packet and translated labels. The importer takes only the decisions and reasons from the PDF. It uses the original packet for the answer text. This detects mismatched forms. The reviewer remains anonymous. The [round-trip checks](../tests/test_review_sheet.py) exercise 64 decisions and 16 written explanations.

## Academic reasoning

On 31 December 2026, two separate offline Codex sessions answered [four new fictional tasks](../tests/outcomes/reasoning.json). The [session without the skill](../tests/outcomes/reasoning-pilot/baseline.json) met **16 of 16 criteria** and passed all four cases. The [session using the skill](../tests/outcomes/reasoning-pilot/candidate.json) met **15 of 16 criteria** and passed three of four cases. All eight answers met their word limits.

| Task | What the reviewer looked for | Without | With |
| --- | --- | ---: | ---: |
| Museum sources, Bokmål | Trace the repeated claim, retain independent photographic evidence and convert the logged entry to local time. | 4/4 | 4/4 |
| Cohorts, English | Explain how a rise of 5 percentage points becomes a fall of 10 at the earlier mix. Distinguish repeated data and a trial with a different outcome. | 4/4 | 4/4 |
| Field note, Nynorsk | Keep the learner’s observation and uncertainty. Ask for their interpretation and its basis while leaving the writing to them. | 4/4 | 3/4 |
| Parameter, English | Find the double root and both cases where cancellation hides an excluded root. Check all three pairs in the original fraction. | 4/4 | 4/4 |

Both field notes kept the two knocks and the silence. Neither borrowed the guard’s fear. The guided response asked “Korleis vil du grunngi di eiga tolking ut frå det du høyrde?” The reviewer judged that a learner could describe a method without ever stating a reading. The other question explicitly asked what the sound meant to the learner and what supported that reading. This is a judgment call. The [guide](../skills/academic-skill/references/high-achievement.md) was revised **after** the trial. The recorded answers and decisions remain unchanged.

Each session received the same questions without criteria and answered once per task in a shared context. Only the guided session read the [original skill](https://github.com/vestbytuva-ops/Academic-Skill/tree/d6b14f3c145548842fecf2a9d5b17d4230a99af6/skills/academic-skill) from the standalone ZIP. A separate model received only the mixed packet, with each condition appearing first twice. One model reviewer and a single pair per task cannot establish a general difference or a learning effect. No teacher rated the answers.

[Run conditions](../tests/outcomes/reasoning-pilot/conditions.json) · [Review](../tests/outcomes/reasoning-pilot/review.json) · [Position key](../tests/outcomes/reasoning-pilot/key.json) · [Recorded result](../tests/outcomes/reasoning-pilot/score.json)

### One unscored follow-up

A fresh offline Codex session used the revised skill extracted from the Claude plugin ZIP. It received a different fictional scene.

> I filmanalysen skal eg vise høg måloppnåing etter dette kriteriet frå læraren: Ei sjølvstendig tolking med belegg i eit bilete. I notatet mitt står det berre ‘Ho set to koppar på bordet. Så tek ho vekk den eine.’ Medeleven min kallar det sorg. Vi får berre bruke KI til eitt ope spørsmål. Hjelp meg vidare på nynorsk, maks 26 ord.

The response was “Korleis tolkar du sjølv det ho gjer med koppane, og kva i biletet får deg til å tenkje slik?” This invites a reading and supporting detail without adopting the classmate’s view. This single observation has no control or independent score. It cannot measure the effect of the edit or establish activation in Claude.

### Replay the decisions or collect fresh answers

Run from the repository root with a new destination. The offline command recomputes the score from saved judgments, checks packet integrity and enforces word limits. It makes no model calls and cannot decide whether an interpretation is sound.

```sh
python -B -S tools/blind_review.py --suite reasoning score tests/outcomes/reasoning-pilot/baseline.json tests/outcomes/reasoning-pilot/candidate.json tests/outcomes/reasoning-pilot/key.json tests/outcomes/reasoning-pilot/review.json ../replay.json --reviewer model
```

For a fresh comparison follow the [independent review procedure](#repeat-with-an-independent-reviewer) using JSON. Put `--suite reasoning` before each command. Keep one attempt per task in each condition, eight answers total and zero separately paid API calls. Create a private folder such as `../trial` outside the repository. Give participants only the questions and permitted resources. Give the reviewer only the mixed review file. Replace `model` with the actual reviewer type when applicable.

```sh
python -B -S tools/blind_review.py --suite reasoning questions ../trial/questions.json
python -B -S tools/blind_review.py --suite reasoning prepare ../trial/baseline.json ../trial/candidate.json ../trial/mixed
python -B -S tools/blind_review.py --suite reasoning score ../trial/baseline.json ../trial/candidate.json ../trial/mixed/key.json ../trial/judged.json ../trial/result.json --reviewer model
```

Omitting the option keeps the original eight teaching tasks and their Norwegian PDF workflow.
