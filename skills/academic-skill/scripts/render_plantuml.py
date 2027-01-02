"""Render one standalone PlantUML diagram to SVG or PNG with a local JAR."""
import argparse
from pathlib import Path
import re
import subprocess


def render(source, jar, image_format):
    markers = re.findall(r"(?im)^[ \t]*(@(?:start|end)\w+)\b", source)
    if [marker.lower() for marker in markers] != ["@startuml", "@enduml"]:
        raise ValueError("Source must contain one @startuml block ending with @enduml.")
    result = subprocess.run(
        ["java", "-Djava.awt.headless=true", "-DPLANTUML_SECURITY_PROFILE=SANDBOX",
         "-jar", str(jar), "-pipe", "-charset", "UTF-8", "-nometadata", f"-t{image_format}"],
        input=source.encode("utf-8"), capture_output=True, check=False,
    )
    if result.returncode or not result.stdout:
        error = result.stderr.decode("utf-8", errors="replace").strip()
        raise ValueError(error or f"PlantUML produced no image. Exit code: {result.returncode}.")
    return result.stdout


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--jar", type=Path, required=True)
    args = parser.parse_args()
    image_format = args.output.suffix.lower().removeprefix(".")
    if image_format not in {"svg", "png"}:
        parser.error("Output must have a .svg or .png extension.")
    if not args.jar.is_file():
        parser.error(f"No PlantUML JAR found at {args.jar}.")
    try:
        data = render(args.source.read_text(encoding="utf-8-sig"), args.jar, image_format)
        with args.output.open("xb") as output:
            output.write(data)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
