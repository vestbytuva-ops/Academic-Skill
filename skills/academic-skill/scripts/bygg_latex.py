"""Compile a local LaTeX project to a new PDF using an installed engine."""

import argparse
from pathlib import Path
import re
from shutil import copyfileobj, which
import subprocess
import sys
from tempfile import TemporaryDirectory


ENGINES = ("tectonic", "latexmk")
REFERENCE_WARNING = re.compile(
    r"undefined (references|citations)|\b(reference|citation) .* undefined|multiply defined labels",
    re.IGNORECASE,
)


def engine_command(engine, executable, source, build_dir, allow_downloads):
    if engine == "tectonic":
        cache = [] if allow_downloads else ["--only-cached"]
        return [executable, "-X", "compile", "--untrusted", "--keep-logs",
                *cache, "--outdir", str(build_dir), str(source)]
    return [executable, "-norc", "-pdf", "-interaction=nonstopmode", "-halt-on-error",
            "-file-line-error", "-latexoption=-no-shell-escape", f"-outdir={build_dir}", str(source)]


def render(source, build_dir, engine, executable, allow_downloads):
    command = engine_command(engine, executable, source, build_dir, allow_downloads)
    try:
        result = subprocess.run(command, cwd=source.parent, capture_output=True, text=True,
                                encoding="utf-8", errors="replace", timeout=180)
    except subprocess.TimeoutExpired as exc:
        raise ValueError(f"{engine}: build timed out after 180 seconds") from exc
    pdf = build_dir / f"{source.stem}.pdf"
    if result.returncode or not pdf.is_file():
        tail = "\n".join((result.stdout + "\n" + result.stderr).splitlines()[-24:])
        raise ValueError(f"{engine} did not produce a PDF.\n{tail}")
    log = pdf.with_suffix(".log")
    diagnostics = log.read_text(encoding="utf-8", errors="replace") if log.is_file() else result.stderr
    warnings = [line.strip() for line in diagnostics.splitlines() if REFERENCE_WARNING.search(line)]
    return pdf, list(dict.fromkeys(warnings))


def compile_tex(source, output, engine="auto", *, allow_downloads=False):
    source = source.resolve()
    if source.suffix.lower() != ".tex" or not source.is_file():
        raise ValueError("Choose the existing .tex root file of the project")
    if output.suffix.lower() != ".pdf" or output.exists():
        raise ValueError("Choose a new .pdf output file")

    if allow_downloads:
        if engine == "latexmk":
            raise ValueError("Use Tectonic with --allow-downloads")
        engine = "tectonic"
    candidates = ENGINES if engine == "auto" else (engine,)
    installed = [(candidate, path) for candidate in candidates if (path := which(candidate))]
    if not installed:
        raise ValueError(f"Install a local LaTeX engine ({' or '.join(candidates)})")

    with TemporaryDirectory(prefix="academic-tex-") as scratch:
        failures = []
        for candidate, executable in installed:
            build_dir = Path(scratch) / candidate
            build_dir.mkdir()
            try:
                pdf, warnings = render(source, build_dir, candidate, executable, allow_downloads)
                break
            except (OSError, ValueError) as exc:
                failures.append(str(exc))
        else:
            raise ValueError("\n\n".join(failures))
        output.parent.mkdir(parents=True, exist_ok=True)
        with pdf.open("rb") as rendered:
            if rendered.read(5) != b"%PDF-":
                raise ValueError(f"{candidate} produced an invalid PDF")
            rendered.seek(0)
            with output.open("xb") as final:
                copyfileobj(rendered, final)
    return candidate, warnings


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--engine", default="auto", choices=("auto", *ENGINES))
    parser.add_argument("--allow-downloads", action="store_true", help="Allow Tectonic to fetch its packages")
    args = parser.parse_args()
    try:
        engine, warnings = compile_tex(args.source, args.output, args.engine, allow_downloads=args.allow_downloads)
    except (ValueError, OSError) as exc:
        parser.exit(1, f"{exc}\n")
    for warning in warnings:
        print(warning, file=sys.stderr)
    print(f"{engine}: {args.output}")


if __name__ == "__main__":
    main()
