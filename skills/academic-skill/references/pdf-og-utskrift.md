# PDFs and print layout

<a id="pdf-og-utskrift"></a>

Start with what the reader needs to do on paper. A report should read coherently, a table should enable comparison and a worksheet needs room for handwritten answers. Follow any supplied teacher, journal or user template. During revision, preserve wording, numbers, captions, sources and order except where changes were requested.

<a id="la-innholdet-forme-siden"></a>
## Let the content shape the page

- **Academic text or report.** Use the actual topic or research question as the title. A short report can start directly with its first paragraph. Add headings where the reader changes questions. Use spacing, type size and weight to show related material. Avoid a summary that merely repeats a clear title and opening paragraph.
- **Worksheet or form.** Place each instruction beside its answer field. Try fitting a realistic answer: a number needs a short line, while three sentences need more space. Keep the question and writing area on the same page.
- **Results or figures.** Two numbers may fit in one sentence; a table is useful when several values share a comparison axis. Put units in column headings, right-align comparable numbers and attach source notes to the table. Label curves, bars and symbols so the figure also works in grayscale.

When a draft feels generic, identify where layout harms the task. Three identical boxes labelled “Method”, “Results” and “Interpretation” may each contain one sentence. On a short report sheet, the method can go in the opening, numbers in a table and interpretation below it. Retain a box when its content genuinely needs isolation, such as a definition used throughout an exercise.

<a id="sett-dokumentet-i-riktig-format"></a>
## Choose the right output format

Use the paper size required by the assignment. Use one reading column for continuous text and give tables the width they need. On A4 or Letter, 11–12 pt body type and about 20 mm margins are starting points, not requirements. Check line length, spacing and binding space at actual print size. Use page numbers on multi-page documents that readers may need to navigate or reorder.

In Word or LibreOffice, edit paragraph and heading styles together. Keep headings with the following paragraph and repeat header rows in long tables. In a spreadsheet, set the print area, repeat row labels and check scaling. If a wide table becomes unreadable, try landscape or divide it at a meaningful column boundary.

For HTML, copy the [print stylesheet](../assets/utskrift.css) beside the HTML file and add `<link rel="stylesheet" href="utskrift.css">` in its head. It uses local fonts and follows the chosen page size on export. Use semantic headings, `<thead>` for column headers and `<figcaption>` for captions. The `number` class right-aligns numeric cells; an empty `answer-space` block leaves room below a question. Adjust its height to the task.

<a id="les-den-eksporterte-siden"></a>
## Inspect the exported pages

Open the PDF after exporting, or preview every printed page of another format. Check page order, then read at actual size and inspect page breaks. Does the first paragraph follow its heading? Is the caption beside the figure? Are column headers and units still available on the next page? Look for clipped fields, orphaned lines and blank pages.

Try selecting text in the PDF; check numbers, footnotes and characters from the document's language. For copied handouts, verify contrast and labels in grayscale. Fix the source, export again and reinspect affected pages. If only source text is available, state what could be checked there and what requires a rendered page.
