# Data reports in Word, Excel and PDF

Use Word for editable prose and embedded chart data, Excel for editable observations, formulas and charts, or PDF for a fixed layout. Deliver the requested formats.

## Prepare a table

For raw observations, complete the [quantitative analysis](kvantitativ-analyse.md) first. Start with the table or cell range supplied. Keep category order and signs. Establish how to handle missing values before export. A blank is not necessarily zero. Use a specific sheet and range or the supplied table as the source. Include a summary only when supported.

Copy the [example structure](../assets/rapport-eksempel.json). Provide `title`, `category` (axis label), `unit`, `series` (one to four short column headings), `rows`, `source` and optionally `summary`. Each row begins with a text label followed by one JSON number per series. Use a decimal point in JSON. Use separate reports for different units. Limit values passed to Excel to 15 significant digits.

For a series with confirmed missing measurements, set `"missing": "blank"` and use JSON `null` at those positions. For example, `[["P", 6], ["Q", null], ["R", 0]]` gives a mean of 3 across two observations. Reject an unclear label such as “—” until its meaning is known. The default still requires every value to be numeric.

The blank option adds an observed count and excludes blanks from the mean and extremes. A wholly missing series has count zero and no mean. Word and PDF show the initial statistics as text. Excel recalculates its formulas when observations change. After changing data, regenerate any text reports and check the interpretation again. Include the source and unit even when all data came from a user message.

Set `language` explicitly for the intended reader. Options are `nb`, `nn`, `en`, `en-GB`, `de`, `fr`, `es` and `pt-BR`. Accepted equivalents include `nb-NO`, `nn-NO`, `en-US`, `de-DE`, `fr-FR` and `es-ES`. Existing input without this field uses Bokmål. Supply the title, summary, categories, units and source in the requested language. The exporter localises generated labels, document language and formatted text numbers. Excel keeps numeric cells and chart references editable, so the viewer’s formatting settings also matter.

## Generate files

Run the [report builder](../scripts/lag_rapport.py) from the skill directory with Python 3.10 or later. Excel uses XlsxWriter, Word uses python-docx and XlsxWriter, and PDF uses ReportLab. For all three, install `python -m pip install python-docx XlsxWriter reportlab` in the environment running the command.

```sh
python scripts/lag_rapport.py ../data.json ../results/report.docx
python scripts/lag_rapport.py ../data.json ../results/all-formats
```

Keep private inputs and outputs outside the skill folder. Choose a new filename ending in `.docx`, `.xlsx` or `.pdf`. Use `--overwrite` only when asked to replace that single file. A new directory with no suffix produces `rapport.docx`, `rapport.xlsx` and `rapport.pdf`. When labels or categories make a PDF chart unreadable, the report retains the complete data table. Word and Excel retain editable charts.

## Verify the result

Check the categories, at least one value from each series, an extreme value, the unit and source against the original. In Word, select the chart and open **Edit Data**. In a copy of the Excel report, change one observation to check that the summary and chart update. Inspect the [PDF](pdf-og-utskrift.md) at actual size, including glyphs, chart labels and repeated table headers across page breaks.

For changes to existing documents with comments, tracked changes, pivot tables or a specific layout, use the [Office workflow](office-filer.md) and a tool that preserves those objects. This generator creates new reports from a table.
