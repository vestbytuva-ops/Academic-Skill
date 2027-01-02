# LaTeX manuscripts and local compilation

<a id="latex-manuskript-og-lokal-kompilering"></a>

Use this workflow for academic articles, reports, theses and other LaTeX projects. Use the [research workflow](forskningsarbeid.md) for questions, evidence and substantive revision. Follow the document class and build method chosen by the user or journal.

<a id="jobb-i-kildene"></a>
## Work in the source files

Find the root file containing `\documentclass` and the files it includes. Preserve names, folder layout, citation keys and figure paths in an existing project. Use `\label` and `\ref` for figures, tables and equations. Check that `\cite` refers to the correct edition. Treat `.bib` entries as metadata; assess claims against the material actually read.

For a new manuscript without a specified template, copy the [main file](../assets/latex/manuskript.tex), [results section](../assets/latex/resultater.tex) and [bibliography](../assets/latex/kilder.bib) into one project folder. The example has multiple files, a table reference, a citation key and a bibliography. Replace the exercise content with the user's own work.

If the project uses Git, review the proposed changes with `git diff --` and the affected paths. Keep edits within the request and explain their effect on the manuscript. Run analyses in the project's existing environment when data and permission are available. Record the input data, command and file used by each table or figure.

To reconcile citation keys in a manuscript and BibTeX file before compilation, see [references and citations](referanseliste.md).

<a id="bygg-og-kontroller"></a>
## Build and check

The [builder](../scripts/bygg_latex.py) requires Python 3.10 or later and a local LaTeX engine. It tries Tectonic with locally cached packages and then Latexmk with pdfLaTeX, if installed. Choose one using `--engine`. Allow Tectonic to fetch missing packages only with `--allow-downloads`. Use the project's normal command if its template requires LuaLaTeX or a custom build rule.

~~~sh
python scripts/bygg_latex.py artikkel/manuskript.tex artikkel/utkast.pdf
~~~

Compile only source files you may handle locally. The script disables shell escape, ignores Latexmk configuration files and runs Tectonic with `--untrusted`. Use a separate project environment for materials requiring stronger isolation.

Open the resulting PDF. Check unresolved references, bibliography, clipped tables, equations and characters in the document's language. Fix the source and rebuild to a new filename. If an engine, package or template is missing, supply the source files and identify what is needed to finish the build. See [PDF and print](pdf-og-utskrift.md) for final page review.
