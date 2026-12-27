"""Compare this Academic Skill installation with a stable GitHub release."""

import argparse
import json
import os
import re
from http.client import HTTPException
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import HTTPRedirectHandler, Request, build_opener

from forskningsdata import distinct_fields, invalid_constant

VERSION = Path(__file__).resolve().parents[1] / "VERSION"
REPOSITORY = "vestbytuva-ops/Academic-Skill"
RELEASES = f"https://github.com/{REPOSITORY}/releases"
ENDPOINT = f"https://api.github.com/repos/{REPOSITORY}/releases/latest"
TIMEOUT = 2
MAX_BYTES = 256 * 1024
NUMBER = r"(?:0|[1-9][0-9]{0,8})"
STABLE = re.compile(rf"v?{NUMBER}(?:\.{NUMBER}){{0,2}}")


def version(text):
    """Accept the project's historical v4 and v4.5 tags alongside v4.8.0."""
    if not isinstance(text, str) or not STABLE.fullmatch(text):
        raise ValueError("Unsupported release version")
    return text.removeprefix("v")


def parts(text):
    values = tuple(int(n) for n in text.split("."))
    return values + (0,) * (3 - len(values))


def read_object(stream):
    data = stream.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("Release metadata is too large")
    obj = json.loads(data.decode("utf-8-sig"), object_pairs_hook=distinct_fields,
                     parse_constant=invalid_constant)
    if not isinstance(obj, dict):
        raise ValueError("Expected a JSON object")
    return obj


def release_version(stream):
    info = read_object(stream)
    if info.get("draft") is not False or info.get("prerelease") is not False:
        raise ValueError("Expected a published stable release")
    tag = info.get("tag_name")
    latest = version(tag)
    if "html_url" in info and info["html_url"] != f"{RELEASES}/tag/{tag}":
        raise ValueError("Unexpected release location")
    return latest


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def fetch_release():
    """Make one public GET with no task input, installation details or GitHub credentials."""
    request = Request(ENDPOINT, headers={
        "Accept": "application/vnd.github+json",
        "User-Agent": "Academic-Skill-update-check",
    })
    try:
        with build_opener(NoRedirect()).open(request, timeout=TIMEOUT) as response:
            if response.status == 200:
                return release_version(response)
    except HTTPError as error:
        error.close()
    except (OSError, HTTPException, ValueError, RecursionError):
        pass
    return None


def check(release_file=None):
    try:
        installed = version(VERSION.read_text(encoding="utf-8-sig").strip())
    except (OSError, ValueError):
        return {"status": "unknown", "source": "installation"}

    result = {"installed": installed, "status": "unknown"}
    if release_file is not None:
        result["source"] = "file"
        try:
            with release_file.open("rb") as stream:
                latest = release_version(stream)
        except (OSError, ValueError, RecursionError):
            return result
    elif os.getenv("ACADEMIC_SKILL_NO_UPDATE_CHECK"):
        return {"installed": installed, "source": "installation", "status": "disabled"}
    else:
        result["source"] = "github"
        latest = fetch_release()

    if latest is None:
        return result
    result["latest"] = latest
    if parts(installed) < parts(latest):
        result.update(status="outdated", url=f"{RELEASES}/latest")
    elif parts(installed) == parts(latest):
        result["status"] = "current"
    else:
        result["status"] = "ahead"
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--release-file", type=Path,
                        help="Compare offline using a saved GitHub release JSON file")
    args = parser.parse_args()
    print(json.dumps(check(args.release_file)))


if __name__ == "__main__":
    main()
