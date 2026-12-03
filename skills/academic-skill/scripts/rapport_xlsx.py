"""Write a native Excel report from an already validated report specification."""

from copy import copy
from pathlib import Path
from shutil import copyfileobj
from statistics import mean
from tempfile import TemporaryDirectory
from textwrap import wrap
from xml.etree import ElementTree as ET
from zipfile import ZipFile


XLSX_CHART = "xl/charts/chart1.xml"
CHART_NS = "{http://schemas.openxmlformats.org/drawingml/2006/chart}"


def preserve_chart_labels(chart, rows):
    """Keep numeric-looking labels as text while retaining their cell references."""
    references = chart.findall(f".//{CHART_NS}cat/{CHART_NS}numRef")
    for reference in references:
        reference.tag = CHART_NS + "strRef"
        cache = reference.find(CHART_NS + "numCache")
        if cache is None:
            continue
        cache.tag = CHART_NS + "strCache"
        format_code = cache.find(CHART_NS + "formatCode")
        if format_code is not None:
            cache.remove(format_code)
        for point in cache.findall(CHART_NS + "pt"):
            point.find(CHART_NS + "v").text = rows[int(point.get("idx"))][0]
    return bool(references)


def _preserve_workbook_labels(path, rows):
    path = Path(path)
    with TemporaryDirectory(dir=path.parent) as directory:
        replacement = Path(directory) / path.name
        with ZipFile(path) as workbook:
            chart = ET.fromstring(workbook.read(XLSX_CHART))
            if not preserve_chart_labels(chart, rows):
                return
            with ZipFile(replacement, "w") as revised:
                for member in workbook.infolist():
                    if member.filename == XLSX_CHART:
                        revised.writestr(copy(member), ET.tostring(chart, encoding="utf-8", xml_declaration=True))
                    else:
                        with workbook.open(member) as source, revised.open(copy(member), "w") as output:
                            copyfileobj(source, output)
        replacement.replace(path)


def merged_text(sheet, row, last_column, text, style):
    sheet.merge_range(row, 0, row, last_column, "", style)
    sheet.write_string(row, 0, text, style)


def write_xlsx(path, data):
    """Write editable observations, linked descriptive statistics and a column chart."""
    import xlsxwriter
    from xlsxwriter.utility import xl_range_abs, xl_rowcol_to_cell

    series, rows = data["series"], data["rows"]
    if data.get("language") == "en":
        summary_name, source_label, unit_label = "Summary", "Source", "Unit"
        stats_headers = ["Series", "Mean", "Minimum", "Maximum"]
    else:
        summary_name, source_label, unit_label = "Oversikt", "Kilde", "Enhet"
        stats_headers = ["Serie", "Gjennomsnitt", "Laveste", "Høyeste"]
    with xlsxwriter.Workbook(path, {"strings_to_formulas": False, "strings_to_urls": False}) as book:
        summary = book.add_worksheet(summary_name)
        raw = book.add_worksheet("Data")
        title = book.add_format({"bold": True, "font_size": 16, "font_color": "#173B49",
                                 "text_wrap": True, "valign": "vcenter"})
        note = book.add_format({"font_color": "#334D57", "text_wrap": True, "valign": "vcenter"})
        header = book.add_format({"bold": True, "bg_color": "#245666", "font_color": "#FFFFFF",
                                  "text_wrap": True, "valign": "vcenter"})
        label = book.add_format({"text_wrap": True, "valign": "vcenter"})
        input_number = book.add_format({"font_color": "#124C87"})

        for sheet in (summary, raw):
            sheet.hide_gridlines(2)
            sheet.set_paper(9)  # A4
            sheet.set_landscape()
            sheet.fit_to_pages(1, 0)
            sheet.set_margins(0.4, 0.4, 0.5, 0.55)
            sheet.set_footer("&R&P / &N")

        raw.set_column(0, 0, 30)
        raw.set_column(1, len(series), 19)
        for row, text in enumerate((data["title"], f'{source_label}: {data["source"]}')):
            merged_text(raw, row, len(series), text, title if row == 0 else note)
            lines = max(1, len(wrap(text, width=30 + 17 * len(series))))
            raw.set_row(row, (24 if row == 0 else 17) * lines)
        raw.write_string(2, 0, unit_label, note)
        raw.write_string(2, 1, data["unit"], label)
        raw.set_row(2, 16 * max(1, len(wrap(data["unit"], 17))))

        headings = [data["category"], *series]
        header_row = 4
        first_data = header_row + 1
        last_data = header_row + len(rows)
        for col, heading in enumerate(headings):
            raw.write_string(header_row, col, heading, header)
        raw.set_row(header_row, max(30, 16 * max(len(wrap(name, 17)) for name in headings)))
        for row_index, (category, *values) in enumerate(rows, first_data):
            raw.write_string(row_index, 0, category, label)
            raw.set_row(row_index, 16 * max(1, len(wrap(category, 27))))
            for col, value in enumerate(values, 1):
                raw.write_number(row_index, col, value, input_number)
        raw.autofilter(header_row, 0, last_data, len(series))
        raw.freeze_panes(first_data, 1)
        raw.repeat_rows(header_row)
        raw.print_area(0, 0, last_data, len(series))

        summary.set_column(0, 0, 33)
        summary.set_column(1, 3, 19)
        merged_text(summary, 0, 3, data["title"], title)
        summary.set_row(0, 26 * max(1, len(wrap(data["title"], 60))))
        merged_text(summary, 1, 3, data["summary"], note)
        summary.set_row(1, 18 * max(1, len(wrap(data["summary"], 86))))
        merged_text(summary, 2, 3, f'{unit_label}: {data["unit"]}', note)
        summary.write_row(header_row, 0, stats_headers, header)
        summary.set_row(header_row, 24)

        chart = book.add_chart({"type": "column"})
        for col, name in enumerate(series, 1):
            stats_row = header_row + col
            source_header = xl_rowcol_to_cell(header_row, col, True, True)
            summary.write_formula(stats_row, 0, f"=Data!{source_header}", label, name)
            summary.set_row(stats_row, 16 * max(1, len(wrap(name, 30))))
            values = [row[col] for row in rows]
            source = "Data!" + xl_range_abs(first_data, col, last_data, col)
            for stat_col, (function, calculate) in enumerate(
                (("AVERAGE", mean), ("MIN", min), ("MAX", max)), 1
            ):
                summary.write_formula(stats_row, stat_col, f"={function}({source})", None, calculate(values))
            chart.add_series({
                "name": ["Data", header_row, col],
                "categories": ["Data", first_data, 0, last_data, 0],
                "values": ["Data", first_data, col, last_data, col],
            })
        chart.set_x_axis({"name": ["Data", header_row, 0]})
        chart.set_y_axis({"name": ["Data", 2, 1], "major_gridlines": {"visible": True}})
        chart.set_legend({"position": "bottom"})
        chart.set_size({"width": 620, "height": 340})
        chart_row = header_row + len(series) + 2
        summary.insert_chart(chart_row, 0, chart)
        summary.print_area(0, 0, chart_row + 17, 3)

    _preserve_workbook_labels(path, rows)
