"""GitHub.com release transport. Only POST new assets after explicit draft approval."""
import argparse
import json
import os
from pathlib import Path
import re
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

if __package__:
    from . import release_assets as assets
else:
    import release_assets as assets


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


class GitHub:
    def __init__(self, repository, token=None):
        if not re.fullmatch(r"[A-Za-z0-9_-]+/[A-Za-z0-9_-][A-Za-z0-9_.-]*", repository):
            raise ValueError("Expected owner/name")
        self.repository = repository
        self.token = token
        self.opener = build_opener(NoRedirect())

    def request(self, url, *, binary=False, upload=None, public=False):
        initial = urlsplit(url)
        if initial.scheme != "https" or initial.netloc != ("github.com" if public else
                "uploads.github.com" if upload is not None else "api.github.com"):
            raise ValueError("Unexpected GitHub endpoint")
        headers = {"Accept": "application/octet-stream" if binary else "application/vnd.github+json",
                   "User-Agent": "academic-skill-release-check"}
        if self.token and not public:
            headers["Authorization"] = "Bearer " + self.token
        if upload is not None:
            headers["Content-Type"] = "text/plain" if url.endswith("=SHA256SUMS") else "application/zip"
        limit = assets.MAX_BYTES if binary else 4 * 1024 * 1024
        for attempt in range(3):
            request = Request(url, headers=headers, data=upload)
            try:
                with self.opener.open(request, timeout=45) as response:
                    if response.status != (201 if upload is not None else 200):
                        raise ValueError("Unexpected GitHub response")
                    content = response.read(limit + 1)
                    if len(content) > limit:
                        raise ValueError("Response too large")
                    return content if binary else json.loads(content)
            except HTTPError as exc:
                with exc:
                    target = exc.headers.get("Location", "")
                    if (not binary or upload is not None or exc.code not in (301, 302, 303, 307, 308)
                            or attempt == 2):
                        raise ValueError(f"GitHub HTTP {exc.code}. Inspect the release before retrying.") from None
                    redirect = urlsplit(target)
                    if redirect.scheme != "https" or redirect.netloc not in (
                        "release-assets.githubusercontent.com", "objects.githubusercontent.com",
                        "github-releases.githubusercontent.com",
                    ):
                        raise ValueError("Unexpected release download host") from None
                    headers.pop("Authorization", None)
                    url = target
            except (URLError, OSError):
                raise ValueError("GitHub request interrupted. Recheck before retrying.") from None
        raise ValueError("Too many redirects")

    def api(self, path, **kwargs):
        return self.request("https://api.github.com/repos/" + self.repository + "/" + path, **kwargs)

    def tag_commit(self, tag):
        item = self.api("git/ref/tags/" + tag)
        if item["ref"] != "refs/tags/" + tag:
            raise ValueError("Unexpected tag reference")
        for _ in range(5):
            target = item["object"]
            if not re.fullmatch("[0-9a-f]{40}", target["sha"]):
                raise ValueError("Invalid tag target")
            if target["type"] == "commit":
                return target["sha"]
            if target["type"] != "tag":
                break
            item = self.api("git/tags/" + target["sha"])
        raise ValueError("Expected a tag resolving to a commit")

    def release(self, rid):
        return self.api(f"releases/{rid}")

    def assets(self, rid):
        for page in range(1, 11):
            data = self.api(f"releases/{rid}/assets?per_page=100&page={page}")
            if not isinstance(data, list):
                raise ValueError("Unexpected assets response")
            yield from data
            if len(data) < 100:
                return
        raise ValueError("Too many assets to verify")

    def download(self, asset_id):
        return self.api(f"releases/assets/{asset_id}", binary=True)

    def public_url(self, tag, name):
        return f"https://github.com/{self.repository}/releases/download/{tag}/{name}"

    def public_download(self, link):
        return self.request(link, binary=True, public=True)

    def upload(self, rid, name, data):
        if not self.token or name not in assets.FILES or type(rid) is not int:
            raise ValueError("Missing authorization or invalid attachment")
        url = f"https://uploads.github.com/repos/{self.repository}/releases/{rid}/assets?name={name}"
        response = self.request(url, upload=data)
        if response.get("name") != name or response.get("state") != "uploaded":
            raise ValueError("Unexpected upload response. Inspect the draft before retrying.")


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--repository", required=True)
    parser.add_argument("--tag", required=True)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--release-id", type=int, required=True)
    parser.add_argument("--sums-digest", required=True)
    parser.add_argument("--mode", choices=("plan", "attach", "published"), default="plan")
    parser.add_argument("--approval", default="")
    args = parser.parse_args()
    try:
        files = assets.validated_assets(args.folder, args.sums_digest)
        token = None if args.mode == "published" else os.environ.get("GITHUB_TOKEN")
        api = GitHub(args.repository, token)
        changes = assets.reconcile(api, args.release_id, args.tag, args.commit, files, mode=args.mode,
                                   approval=args.approval)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        parser.error(str(exc))
    if args.mode == "plan":
        print("Missing from draft:", ", ".join(changes) or "none")
    else:
        print("Verified all three remote assets for", args.tag)


if __name__ == "__main__":
    main()
