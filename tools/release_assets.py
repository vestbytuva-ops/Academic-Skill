"""Plan or resume a verified attachment to an existing GitHub draft. Never publish it."""
import hashlib
from pathlib import Path
import re


FILES = ("academic-skill-chatgpt-plugin.zip", "academic-skill-claude-plugin.zip", "academic-skill.zip", "SHA256SUMS")
MAX_BYTES = 32 * 1024 * 1024


def validated_assets(folder, expected):
    """Only accept a manifest digest from the separate, read-only verification job."""
    folder = Path(folder)
    if folder.is_symlink() or {p.name for p in folder.iterdir()} != set(FILES):
        raise ValueError("Expected exactly four verified assets")
    assets = {}
    for name in FILES:
        path = folder / name
        if path.is_symlink() or not path.is_file() or not 0 < path.stat().st_size <= MAX_BYTES:
            raise ValueError(f"Invalid local asset {name}")
        assets[name] = path.read_bytes()
    sums = "".join(f"{hashlib.sha256(assets[name]).hexdigest()}  {name}\n" for name in FILES[:-1]).encode("ascii")
    if assets["SHA256SUMS"] != sums or hashlib.sha256(sums).hexdigest() != expected:
        raise ValueError("Release bytes do not match the approved checksums")
    return assets


def check_identity(api, release_id, tag, commit, *, draft):
    if not re.fullmatch(r"v(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}", tag):
        raise ValueError("Expected a stable version tag")
    if type(release_id) is not int or release_id <= 0 or not re.fullmatch("[0-9a-f]{40}", commit):
        raise ValueError("Expected a numeric release ID and full commit SHA")
    if api.tag_commit(tag) != commit:
        raise ValueError("Remote tag differs from the verified commit")
    release = api.release(release_id)
    if (release.get("id") != release_id or release.get("tag_name") != tag or release.get("draft") is not draft
            or release.get("prerelease") is not False):
        raise ValueError("The target release changed or its state is ineligible")


def reconcile(api, release_id, tag, commit, files, *, mode="plan", approval=""):
    """Preflight every existing file, then recheck before each additive upload."""
    if mode not in ("plan", "attach", "published") or set(files) != set(FILES):
        raise ValueError("Invalid operation or incomplete files")
    if mode == "attach" and approval != f"ATTACH {tag} {release_id}":
        raise ValueError("Explicit attachment confirmation required")
    draft = mode != "published"

    def check():
        check_identity(api, release_id, tag, commit, draft=draft)

    check()
    found = {}
    for item in api.assets(release_id):
        name = item.get("name")
        if name not in FILES:
            continue
        if name in found or type(item.get("id")) is not int or item["id"] <= 0:
            raise ValueError("Duplicate asset or invalid asset ID")
        if item.get("state") != "uploaded" or item.get("size") != len(files[name]):
            raise ValueError(f"Unfinished or different asset {name}")
        if api.download(item["id"]) != files[name]:
            raise ValueError(f"Conflicting contents for {name}")
        if not draft:
            link = api.public_url(tag, name)
            if item.get("browser_download_url") != link or api.public_download(link) != files[name]:
                raise ValueError(f"Public URL or content mismatch for {name}")
        found[name] = item["id"]
    missing = [name for name in FILES if name not in found]
    if mode == "published" and missing:
        raise ValueError("Published release is incomplete")
    if mode == "attach":
        for name in missing:
            check()
            api.upload(release_id, name, files[name])
        if missing:
            if reconcile(api, release_id, tag, commit, files):
                raise ValueError("Assets not visible after upload. Inspect the draft before retrying.")
    check()
    return missing
