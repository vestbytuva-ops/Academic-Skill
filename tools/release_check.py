"""Read-only checks for a proposed release from an existing, exact version tag."""
import argparse
import hashlib
from io import BytesIO
import json
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile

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


PLUGIN_MANIFESTS = {
    "academic-skill-chatgpt-plugin.zip": "plugin.json",
    "academic-skill-claude-plugin.zip": ".claude-plugin/plugin.json",
}
ARCHIVES = (*PLUGIN_MANIFESTS, "academic-skill.zip")
SUMS = "SHA256SUMS"


def checksums(files):
    return "".join(f"{hashlib.sha256(files[name]).hexdigest()}  {name}\n" for name in ARCHIVES).encode("ascii")


def expected_assets():
    generated = dict(build.generated_files())
    files = {path.name: data for path, data in build.distributions(generated)}
    if sorted(files) != list(ARCHIVES):
        raise ValueError("Expected exactly the three upload archives")
    return {**files, SUMS: checksums(files)}


def verify_folder(folder, expected):
    if folder.is_symlink() or not folder.is_dir() or {p.name for p in folder.iterdir()} != set(expected):
        raise ValueError("Expected exactly three archives and their SHA256SUMS")
    for name, content in expected.items():
        path = folder / name
        if (path.is_symlink() or not path.is_file() or path.stat().st_size != len(content)
                or path.read_bytes() != content):
            raise ValueError(f"Unexpected bytes in {name}")


def check_member_names(names):
    """Validate portable paths before extracting only locally matched bytes into an empty directory."""
    if len({name.casefold() for name in names}) != len(names):
        raise ValueError("Overlapping archive entries")
    for name in names:
        if ("\\" in name or ":" in name or any(part in ("", ".", "..") or part.endswith((" ", "."))
                                                   for part in name.split("/"))):
            raise ValueError("Unsafe archive path")


def verify_extracted(files, version):
    # Input bytes must come from the local builder or match them exactly.
    with TemporaryDirectory() as directory:
        roots = []
        for index, name in enumerate(ARCHIVES):
            # The runner's temporary root may itself be an alias (macOS /var or Windows short names).
            folder = Path(directory).resolve() / str(index)
            folder.mkdir()
            with ZipFile(BytesIO(files[name])) as package:
                check_member_names(package.namelist())
                if package.testzip():
                    raise ValueError(f"Corrupt archive entry in {name}")
                package.extractall(folder)
            manifest = PLUGIN_MANIFESTS.get(name)
            root = folder / ("skills/academic-skill" if manifest else "academic-skill")
            if not (root / "SKILL.md").is_file() or (root / "VERSION").read_bytes() != (version + "\n").encode():
                raise ValueError(f"Invalid upload root or VERSION in {name}")
            if manifest:
                plugin = json.loads((folder / manifest).read_text(encoding="utf-8"))
                if plugin["version"] != version or plugin["name"] != root.name:
                    raise ValueError("Invalid embedded plugin identity")
            roots.append({p.relative_to(root): p.read_bytes() for p in root.rglob("*") if p.is_file()})
        if any(root != roots[0] for root in roots[1:]):
            raise ValueError("The installations would contain different skill files")


def check_uploads(tag, *, stage=None, downloads=None):
    errors = build.build(check=True)
    if errors:
        raise ValueError("\n".join(errors))
    files = expected_assets()
    verify_extracted(files, validate_tag(tag))
    if stage is not None:
        if stage.resolve().is_relative_to(build.ROOT.resolve()):
            raise ValueError("Stage in a new directory outside this checkout")
        stage.mkdir()
        for name, content in files.items():
            with (stage / name).open("xb") as stream:
                stream.write(content)
        verify_folder(stage, files)
    if downloads is not None:
        verify_folder(downloads, files)
    return files[SUMS].decode("ascii")


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("tag")
    parser.add_argument("--commit", help="Expected full commit SHA")
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--stage", type=Path, help="Verify and write four assets in a new external folder")
    action.add_argument("--verify-downloads", type=Path, help="Compare the four downloaded files")
    args = parser.parse_args()
    try:
        commit = verify_identity(args.tag, expected_commit=args.commit)
        if args.stage or args.verify_downloads:
            print(check_uploads(args.tag, stage=args.stage, downloads=args.verify_downloads), end="")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))
    print(args.tag, commit)


if __name__ == "__main__":
    main()
