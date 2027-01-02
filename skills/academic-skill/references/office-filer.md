# Work with Office files

<a id="arbeid-med-office-filer"></a>

Use the [data report workflow](datarapporter.md) to create new Word or Excel files from a numeric table, optionally with a PDF containing the same data. For edits to an existing workbook or document, start from the original and preserve its structure.

Work from the file or excerpt named in the request. State which paragraph, sheet or slide you could actually inspect when access is limited.

For a separate editable bibliography, see [reference styles](referansestiler.md). Before an anonymous submission, see the [submission check](innleveringskontroll.md). Preserve source fields and tracked changes during review-only tasks.

| Material | Check before interpretation or editing |
| --- | --- |
| Word | Find the relevant paragraph, table or comment. Preserve necessary structure, formatting, citations and quotations. |
| Excel | Confirm sheet, cell range, columns, formulas and units. Tie calculations to specific cells. Handle blanks or missing values before computing. |
| PowerPoint | Find the slide, image and speaker notes. Check legibility, order, units and consistency with the underlying numbers. Use [PowerPoint design and animation](powerpoint-design.md) for layout and motion. |

In Claude.ai, look for uploads in `/mnt/user-data/uploads/` when available; put requested deliverables in `/mnt/user-data/outputs/` and keep intermediate files separate. For local agents, use actual project paths. Follow the tools and access available in this session.

Offer the change in conversation or create a new copy when the user requests a file. Edit an existing file in place only when explicitly asked and the necessary tools are available. Check that a deliverable exists and can be opened as far as the tools permit. If you only have an excerpt or lack file tools, provide a transferable calculation, text or edit and state what the excerpt supports. Reopen generated files to inspect them. Pasted cells can be checked directly.

**Example.** For a before/after comparison, calculate the difference only for rows with both values. List the included rows and missing values. A blank cell indicates missing data, not zero.
