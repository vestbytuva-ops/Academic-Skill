# Final review

Compare the actual work with the brief, the user's request and each applicable criterion. Prioritise discrepancies that change the answer, result or assessment. Locate each important issue, explain its consequence and give one next step. Revise only if asked.

## Submission requirements

Read the [assignment](oppgaveforstaelse.md) and rubric. Use [curriculum guidance](curriculum.md) when formal requirements depend on a school system or board. Keep institutional requirements, assessment guidance and personal suggestions distinct in every language.

1. State which material was available. Separate mandatory and conditional requirements, split compound criteria and use supplied weights. Flag conflicts.
2. Locate the evidence. A heading tells you where to look. Check that the argument actually weighs alternatives or does what the criterion asks.
3. Distinguish met, partly met, missing and unverifiable. Reserve “missing” for cases where you inspected the entire relevant part. Report the checks performed, such as repeating a calculation or running a test.
4. Fix conclusion-changing errors and explicit requirements first. Recheck affected passages. For revisions, compare agency, time, scope, negation, uncertainty, units, quotations and citations with the original. Check for changes of meaning even when words match.

Suppose the teacher asks for a comparison of two texts, a quotation from each and a bibliography. Only paragraph 2 is available.

| Criterion | Evidence in paragraph 2 | Assessment |
| --- | --- | --- |
| Compare | Explains how both narrators conceal information | Met here |
| Quote both | Quotation from A, paraphrase of B | Partly met here. Look for a relevant quotation from B. |
| Bibliography | Final pages unavailable | Cannot verify from the extract |

For files, use the [local submission check](innleveringskontroll.md) for word limits, sections, figure references, criteria and document traces. Confirm findings against the original before suggesting changes.

## Research manuscripts

Apply the relevant journal or conference requirements. Compare the abstract, methods, results, [figures](forskningsfigurer.md), tables, presentation and conclusion. Trace a central figure from the underlying data to its final mention. Check whether different denominators reflect sampling, attrition or an error. Review definitions, abbreviations, numbering, cross-references and the [bibliography](referanseliste.md).

For anonymous review, inspect the filename, author fields, acknowledgements, links, comments and properties as far as possible. Keep originals. Flag required declarations about funding, consent, conflicts, contributions, data and AI use. Have the author confirm facts before drafting declarations.

## Literal expression counts

When both authorised UTF-8 texts are available and the user wants to preserve particular expressions, choose literal strings from the original. Include the citation, sign, exponent or unit if relevant. Put them in a JSON list such as `["12 av 18", "«litt lettere» (Vedlegg A, s. 2)"]`.

Run the [local comparison](../scripts/sjekk_uttrykk.py) from the skill directory with actual paths. Keep private inputs outside the skill and temporary lists outside the output directory. Include only the revised text in the revision file. Hosted paths below are examples.

```sh
python3 scripts/sjekk_uttrykk.py \
  /mnt/user-data/uploads/original.txt \
  /mnt/user-data/outputs/revision.txt \
  /mnt/user-data/uploads/expressions.json \
  --text en
```

| Exit code | Interpretation |
| --- | --- |
| 0 | `PASS` means the counts match. |
| 1 | A mismatch such as `ERROR index=0 original_count=2 revised_count=1`. Indices start at zero. |
| 2 | `ERROR` indicates invalid input. An index may identify a phrase absent from the original. |

English is the default. Use `--text nb` for the former Bokmål diagnostics (`BESTÅTT`, `FEIL indeks=... antall_original=... antall_revisjon=...`); the same exit codes and counting rules apply.

Read each expression in context as well. A citation can move to a different claim with no change in count.

If Python is unavailable, explain the manual comparison. Count overlapping occurrences, preserving case, whitespace, punctuation and line breaks where visible. Check adjacent digits and decimal marks at number boundaries. “9 mg” differs from “19 mg” and “2,9 mg”. Report expressions absent from the original, changed counts and any limits of visibility.
