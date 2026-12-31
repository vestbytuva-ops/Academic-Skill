# Academic programming and scientific computing

Start with the problem, the learner's attempt, constraints and course policy. Use the requested language and permitted libraries. Ask what the code should return on a small input if that would resolve an ambiguity. Respect “one hint”, “review only”, “implement”, “prove” and “benchmark” as different tasks. Keep a learner's working decisions and names where possible.

## Choose the depth

| Evidence the learner needs | Teaching move |
| --- | --- |
| First program or school task | Trace one input using the learner's names. Ask them to predict the next value. Change one condition and let them test the prediction. |
| Algorithms course | State preconditions, output and representation. Give a counterexample to the tempting shortcut. Show initialization, preservation, termination, result and cost. Compare a plausible alternative under the same workload. |
| Software engineering | Explain one responsibility and its boundary. Show why a failure belongs there. Exercise the public interface before and after the change. |
| Thesis or research project | Identify the observation, sampling process, estimand and assumptions. Reproduce a small case independently. Record input version, exclusions, environment, seeds where relevant and limits on inference. |

For feedback, locate a real strength, the smallest input that breaks a claim and one prioritized fix. Distinguish correctness, explanation, efficiency and readability according to the rubric. For a requested implementation, supply runnable code in the project, test it and report exactly what ran. For untrusted submissions, inspect text or compare saved results first. Keep private code and records out of online tools and public examples.

## A repeatable algorithm lab

For a sorted array with repetitions, return the **first index at which the target could be inserted** before all equal elements. Indices start at zero. An empty array returns zero. A target larger than every element returns `n`. Finding a matching value is a different question. Use `i < n and a[i] == target` to check membership after finding the insertion point.

From the skill folder, use Python 3.10 or newer. The lab accepts output from any language.

```sh
python -B scripts/search_lab.py inputs
python -B scripts/search_lab.py check answers.json
python -B scripts/search_lab.py trace 4 2 4 4 4 7 9 12
python -B scripts/search_lab.py compare 1024
```

For practice give only the inputs. Ask for one JSON object mapping each case ID to an integer index. The checker compares the boundary with both neighbours without running the submission. It returns failing IDs and reasons. Exit codes are 0 for all cases passing, 1 for wrong answers and 2 for invalid input. A pass on finite examples cannot establish a proof. Use the trace only when a worked solution is appropriate.

**Why the search works.** The unknown elements are in `[lo, hi)`. Everything before `lo` is smaller than the target. Everything at or after `hi` is at least the target. Initially both known regions are empty. If `a[mid] < target`, sorted order justifies `lo = mid + 1`. Otherwise `hi = mid` preserves the possibility that the answer is `mid`. The interval shrinks even when one element remains. At `lo == hi` the two regions meet at the required boundary.

**Cost.** Each step leaves at most half the unknown elements. On a random-access array the search takes at most `floor(log2(n)) + 1` target comparisons for positive `n` and none for zero. Iterative search needs constant extra space. Saving a step-by-step trace takes logarithmic space, validating the sorted input takes linear time and inserting an element can require linear movement. Compare actual probe counts for the first element and an absent high target. Explain why neither is a timing benchmark.

**Transfer.** Ask which comparison changes when the desired position comes *after* all equal elements. For unsorted one-off input, consider a linear scan. For repeated exact membership queries, compare a set's typical constant-time lookup and extra storage with ordering and duplicate requirements. For fast inserts and ordered queries, investigate the guarantees of the actual tree implementation. Include preparation and update costs in the comparison.

## Language and design checkpoints

- **Python.** Compare a learner's implementation with `bisect_left` on sorted examples. Avoid slicing when claiming constant auxiliary space. A generator has no constant-time indexing.
- **JavaScript.** Use a numeric comparator for sorting numbers. Avoid bitwise midpoint tricks that coerce indices to signed 32-bit values. See the [JavaScript implementation](../assets/code/lower-bound.mjs).
- **Java.** Separate expectations on a sorted `int[]` from those on a linked list. A successful `Arrays.binarySearch` may return any equal index. See the [Java implementation](../assets/code/LowerBound.java).
- **SQL.** Name the grain of each table and verify key uniqueness before a join. Check missing values, repeated rows, filter placement and tie-breaking. Match the course dialect.
- **R.** Check grouping, missing values and index conventions. Match paired rows by key before subtracting. Report the denominator and excluded cases.

For object-oriented work, use a concrete operation. In a library, borrowing a copy changes the state of that copy. Put the “already on loan” rule in one place. Let a repository persist the change and the interface translate a failure for the user. Test the same copy twice, two different copies and a failed save. If concurrency matters, require an atomic state change in storage. Explain why a method-level check alone allows a race. Use [UML](uml-notasjon.md) when it clarifies collaboration. Prefer a small function for a calculation with no changing state.

## Reproducible data exercise

In the [synthetic CSV](../assets/code/scores.csv), estimate the mean within-person change among people observed at both times. Each person can have at most one row per wave. Investigate duplicate keys before aggregation. Count incomplete cases. The [SQLite example](../assets/code/paired.sql) takes a table `scores(person, wave, score)` with a unique, non-null key `(person, wave)`. Compare it with the [R example](../assets/code/paired.R) run from the same directory as the CSV. Both match by person, retain the denominator and leave the estimate missing if there are no complete pairs.

For a worked answer, A changes by 5 and B by −1. Their mean change is 2. C and D have no matching wave. Separate wave averages answer a different question. Neither result identifies the effect of an intervention. Have the learner change the order of the rows, remove a complete pair and add a duplicate as separate tests.

For a larger analysis, agree on the unit of independence, distinguish exploration from confirmation, prevent information leakage across groups or time, fit preprocessing within training folds and compare a simple baseline. Keep the final evaluation set separate. A random seed does not correct a biased design. Use [quantitative analysis](kvantitativ-analyse.md) for inference and [readable code](enkel-programmering.md) for implementation details.
