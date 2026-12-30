"""Read-only checks for a proposed release from an existing, exact version tag."""
import argparse
import json
from pathlib import Path
import re
import subprocess

if __package__:
    from . import build
else:
    import build


TAG = re.compile(r"v(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}")
SHA = re.compile(r"[0-9a-f]{40}")


def git(*args):
    run = subprocess.run(["git", *args], cwd=build.ROOT, capture_output=True, encoding="utf-8")
    if run.returncode:
        raise ValueError("Cannot resolve the checkout, index or exact local tag")
    return run.stdout.strip()


def validate_tag(tag):
    if not isinstance(tag, str) or TAG.fullmatch(tag) is None:
        raise ValueError("Supply an existing vMAJOR.MINOR.PATCH tag")
    return tag[1:]


def verify_identity(tag, *, expected_commit=None):
    version = validate_tag(tag)
    commit = git("rev-parse", "--verify", "HEAD^{commit}")
    tagged = git("rev-parse", "--verify", "refs/tags/" + tag + "^{commit}")
    if not SHA.fullmatch(commit) or tagged != commit or expected_commit is not None and commit != expected_commit:
        raise ValueError("HEAD, approved commit and tag must agree")
    if git("status", "--porcelain=v1", "--untracked-files=all"):
        raise ValueError("Release checks require a clean checkout")
    manifest = json.loads((build.ROOT / "plugin.json").read_text(encoding="utf-8"))
    if manifest.get("version") != version:
        raise ValueError("Release tag differs from plugin.json version")
    # Regenerate expectations in memory only. A stale VERSION, marketplace
    # descriptor or client manifest must fail before any build can replace it.
    for path, data in build.generated_files():
        if path.is_symlink() or not path.is_file() or build.read_bytes(path) != data:
            raise ValueError("Missing or stale " + path.relative_to(build.ROOT).as_posix())
    return commit


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("tag")
    parser.add_argument("--commit", help="Expected full commit SHA")
    args = parser.parse_args()
    try:
        commit = verify_identity(args.tag, expected_commit=args.commit)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))
    print(args.tag, commit)


if __name__ == "__main__":
    main()
