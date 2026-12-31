"""Create a Word report, PDF or Excel workbook from one labelled data table."""
import argparse
from decimal import Decimal
from importlib import import_module
import json
import math
import os
from pathlib import Path
import re
from tempfile import TemporaryDirectory

from report_labels import labels_for


FORMATS = ("docx", "xlsx", "pdf")
INVALID_XML = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]")


def check_text(value, field, *, optional=False):
    if not isinstance(value, str) or (not optional and not value.strip()):
        raise ValueError(f"{field}: expected text" + ("" if optional else " with a value"))
    if INVALID_XML.search(value) or len(value.encode("utf-16-le")) // 2 > 32767:
        raise ValueError(f"{field}: text cannot be represented in an Office cell")


def validate(data):
    if not isinstance(data, dict):
        raise ValueError("Expected a JSON object with title, category, series and rows")
    for key in ("title", "category", "unit", "source"):
        check_text(data.get(key), key)
    check_text(data.get("summary", ""), "summary", optional=True)
    labels_for(data.get("language", "nb"))
    series = data.get("series")
    if not isinstance(series, list) or not 1 <= len(series) <= 4:
        raise ValueError("series must contain one to four column names")
    for name in series:
        check_text(name, "series")
    if len({name.strip().casefold() for name in series}) != len(series):
        raise ValueError("Every series needs a distinct name")
    if data.get("missing", "reject") not in ("reject", "blank"):
        raise ValueError('missing must be "reject" or "blank"')
    rows = data.get("rows")
    if not isinstance(rows, list) or not rows:
        raise ValueError("rows must contain at least one data row")
    if len(rows) > 1048576 - 5:
        raise ValueError("The observations exceed the available rows on the Excel data sheet")
    for index, row in enumerate(rows, 1):
        if not isinstance(row, list) or len(row) != 1 + len(series):
            raise ValueError(f"Row {index}: expected a label and {len(series)} numbers")
        check_text(row[0], f"Row {index} label")
        for name, number in zip(series, row[1:]):
            if number is None and data.get("missing") == "blank":
                continue
            if type(number) not in (int, float):
                raise ValueError(f"Row {index}, {name}: expected a number")
            try:
                finite = math.isfinite(number)
            except OverflowError:
                finite = False
            if not finite or Decimal(str(number)) != Decimal(format(number, ".15g")):
                raise ValueError(f"Row {index}, {name}: expected a finite number with at most 15 significant digits")
    return {"summary": "", "language": "nb", **data}


def write_format(path, data):
    extension = path.suffix[1:].lower()
    module = import_module("rapport_" + extension)
    getattr(module, "write_" + extension)(path, data)


def read_decimal(token):
    # Check the source token before conversion can round a measured value to zero or one.
    exact = Decimal(token)
    number = float(exact)
    if not math.isfinite(number) or Decimal(format(number, ".15g")) != exact:
        raise ValueError(f"Cannot preserve {token} at Excel's 15-significant-digit precision")
    return number


def generate(source, destination, *, overwrite=False):
    """Publish a new report atomically, or replace an explicitly selected file."""
    if source.resolve() == destination.resolve():
        raise ValueError("Choose a destination different from the source data")
    data = validate(json.loads(source.read_text(encoding="utf-8-sig"), parse_float=read_decimal))
    suffix = destination.suffix.lower()
    if suffix and suffix[1:] not in FORMATS:
        raise ValueError("Output must end in .docx, .xlsx or .pdf, or name a new directory without a suffix")
    exists_message = f"{destination} already exists. Choose a new output file or use --overwrite."
    if not suffix:
        if overwrite:
            raise ValueError("--overwrite requires a single .docx, .xlsx or .pdf output file")
        if os.path.lexists(destination):
            raise ValueError("For all three formats, choose a new output directory")
    elif not overwrite and os.path.lexists(destination):
        raise FileExistsError(exists_message)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination.parent) as temporary:
        staged = Path(temporary) / "report"
        staged.mkdir()
        if suffix:
            output = staged / ("rapport" + suffix)
            write_format(output, data)
            try:
                if overwrite:
                    os.replace(output, destination)
                elif os.name == "nt":
                    os.rename(output, destination)
                else:
                    # Publish the completed file without replacing an existing path.
                    os.link(output, destination)
            except FileExistsError as exc:
                raise FileExistsError(exists_message) from exc
        else:
            for extension in FORMATS:
                write_format(staged / ("rapport." + extension), data)
            staged.rename(destination)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="UTF-8 JSON report data")
    parser.add_argument("destination", type=Path, help="Output file, or a new directory for all three formats")
    parser.add_argument("--overwrite", action="store_true", help="Replace an existing single report file")
    args = parser.parse_args()
    try:
        generate(args.source, args.destination, overwrite=args.overwrite)
    except ModuleNotFoundError as exc:
        parser.exit(1, f"Missing Python module: {exc.name}. See references/datarapporter.md for the format requirements.\n")
    except (OSError, ValueError) as exc:
        parser.exit(1, f"{exc}\n")


if __name__ == "__main__":
    main()
