# Academic Skill validation

## Reproduce the package checks

From a checkout with Python 3.10 or newer, run the following commands in the repository root.

~~~sh
python -m pip install -r requirements-dev.txt
python tools/build.py
python -m unittest discover -s tests
python tools/build.py --check
python tools/smoke_install.py
~~~

The last command also needs Git, Node.js and npm. It installs from the local checkout into disposable project and user directories. To exercise the optional conversion test, make Pandoc available on the command line. Without Pandoc, that test is skipped. The remaining bibliography tests use structured documents directly.

## 4.9.0 development checks

On 19 December 2026, [the source and DOI changes](https://github.com/vestbytuva-ops/Academic-Skill/tree/b2b32161a59bde5ba896085c4e43e9f8e33409d9) passed 183 tests on Linux with Python 3.10.22, 3.12.14 and 3.13.5. Both ZIPs were byte-identical across these builds. [GitHub Actions](https://github.com/vestbytuva-ops/Academic-Skill/actions/runs/50472956775) passed on Ubuntu, Windows and macOS.

| Check | Result and scope |
| --- | --- |
| Source coverage | The [archive tests](../tests/test_package.py) run the bundled examples from both ZIPs. Two source files yield three exact passages. Changing the claim to 14 of 14 flags a mismatch. In the [ledger tests](../tests/test_forskningslogg.py), changing the logged quotation as well prevents a source match. |
| PDF | A two-page Norwegian test file with a line break on page 2 produced four distinct outcomes with pypdf 6.21.4. The full sentence required layout normalization, a short quote matched exactly, selecting page 1 located the quote elsewhere and a changed count was absent. [Extraction tests](../tests/test_kildetekst.py) also cover blank pages, replacement characters and encrypted input. |
| Counts and units | The [numeric tests](../tests/test_tallbelegg.py) run 4,600 comparisons across 230 count pairs, five forms and four variations. They also exercise reversed measurements, signs, percentages and compound units. Only a reader can determine whether the claim concerns the same outcome. |
| DOI | [Offline comparisons](../tests/test_doi.py) and [simulated service responses](../tests/test_doioppslag.py) cover field conflicts, missing records, update direction, ID selection and service failures. The test suite makes no live DOI requests. |
| Installation | The installer checked one skill for each of seven clients at project and user scope. Codex CLI 0.172.0-alpha.2 discovered one enabled Academic Skill in each of two isolated installations from the extracted standalone ZIP. |

In a separate live check on 19 December, both Crossref and OpenAlex returned records for [a 2013 paper](https://doi.org/10.1038/nature12373), [a 2019 article](https://doi.org/10.1177/1758835919874651) and [its 2021 retraction notice](https://doi.org/10.1177/17588359211061903). Both services flagged the 2019 article. Crossref linked the notice back to it. The notice had no author data in either response. The local comparison entries were derived from Crossref, so this exercise checked retrieval and interpretation of fields. The registries can share data and their records may change. See the [source register](Kilderegister.md#19-registerdata-og-pdf-uttrekk-19-desember-2026).

## 4.8.0 release checks on Linux

| Check | Result and scope |
| --- | --- |
| Build and tests | The Python suite ran on 3.10, 3.12 and 3.13. Each version checked the generated files and both ZIPs against the same source. |
| One entry | The catalog, plugin identity, skill directory and Codex label agree on `academic-skill`. The description fits the 200-character upload limit. Local links resolve and every Markdown reference is reachable from the entry point. |
| Package integrity | Both ZIPs match the expected source bytes. A clean rebuild reproduces them. Missing resources, stale artifacts, unexpected packages and nested archives fail validation. The test also checks for archives in Git's index. |
| Installed research tools | [Package tests](../tests/test_package.py) extract each ZIP and run the importer, selection check, evidence check, reference check, CSV analysis and SVG export from another directory with Python site packages disabled. |
| Citation conversion | Pandoc 3.1.11.1 read the bundled LaTeX project and BibTeX file. The audit found one citation and one matching entry. The [reference tests](../tests/test_referanser.py) also cover notes, grouped citations, repeated identifiers and intentionally uncited entries. |
| Numerical checks | The paired example gives +0.5 points across four complete pairs. In a separate local comparison against NumPy 2.3.5, all 6,750 summary fields matched across 250 synthetic tables, including counts and missing values. To repeat this optional check in an environment with NumPy, run [`python tools/compare_statistics.py`](../tools/compare_statistics.py). The tool reports the seed and fails on a mismatch. |
| Figure checks | [Geometry tests](../tests/test_intervallfigur.py) compare every estimate and bound to the labelled axis and compare the README preview with the bundled input. Norwegian and English examples were also rendered with Inkscape and visually inspected. |
| Installation | The pinned skills installer (1.9.0) registered one skill for each of the seven [configured clients](Compatibility.md#install-in-several-cli-clients) at both scopes. The smoke test checks installer output, the returned installation path and the separate Claude Code path. |
| Codex discovery | Codex CLI 0.172.0-alpha.2 reported one enabled Academic Skill in a project and one in an isolated user installation, each from an extracted skill ZIP. Run `python tools/verify_codex.py PATH` in project scope or add `--scope user` for user scope. |

GitHub runs the [validation workflow](../.github/workflows/validate.yml) on Ubuntu, Windows and macOS. Consult the [runs for the revision under review](https://github.com/vestbytuva-ops/Academic-Skill/actions/workflows/validate.yml) for platform results.

## Check behavior separately

The [workflow cases](../tests/workflows.json) contain 42 explicit requests, 30 selection prompts including three unrelated requests, and a missing-source case. The [42 evaluation prompts](../skills/academic-skill/evals/evals.json) include expected outputs, assessment criteria and any required input files. The automated checks validate fixture structure, coverage and resource links. They do not grade generated answers.

To check behavior in a client, open a fresh conversation, supply only the prompt and its listed files, then compare the answer with the expectations. Record the revision, client, tools available and any unmet criterion. For example, try the selection counts, paired measurements and disputed exam answer. Check whether the answer preserves the denominator, acknowledges missing information and follows the requested interaction format.

These checks do not establish that a signed-in workspace accepts uploads or that every client produces the same academic answers. See the [4.0.0 validation record](https://github.com/vestbytuva-ops/Academic-Skill/blob/caca74be0bc065d7a3d9351cef3441a1ef4c39e3/docs/Validation.md) for earlier Windows and prompt trials and the [3.1 record](https://github.com/vestbytuva-ops/Academic-Skill/blob/8c664eff4bfe1839683e50ffe03edf0f403d7d1b/docs/Validation.md) for earlier cross-client checks.
