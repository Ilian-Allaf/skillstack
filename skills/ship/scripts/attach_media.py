"""Attach a capture or a video to a PR so it plays in the page.

Usage:
  python -I attach_media.py <file> [--repo <owner/name>] [--type <mime>]
  python -I attach_media.py --check-body <body.md> [--captures]

The upload posts the file to GitHub's user attachments and prints one line: the
bare URL to put alone in a paragraph of the PR body. A release asset, blob,
raw, branch, or CI artifact URL never plays, and neither does a URL that differs
from the bare one in case, scheme, or shape, so --check-body rejects them. An
image embed can never play a video; pass --captures when the body's image
embeds are screenshots. A URL or a tag inside code renders as text, so the
check ignores it. Uploading needs `gh`, logged in or given GH_TOKEN or
GITHUB_TOKEN; checking a body needs no network access.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

TYPE_BY_SUFFIX = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".gif": "image/gif",
    ".webp": "image/webp",
    ".svg": "image/svg+xml",
    ".mp4": "video/mp4",
    ".mov": "video/quicktime",
    ".webm": "video/webm",
}
VIDEO_SUFFIXES = {".mp4", ".mov", ".webm"}
UPLOAD_HOST = "https://uploads.github.com"
IMAGE_BYTES = 10 * 1024 * 1024
VIDEO_BYTES = 100 * 1024 * 1024
UUID = r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}"
# The one shape the page plays. Case and scheme are part of it: the host and the
# id are lowercase, and a URL that differs gives a link or a broken embed instead.
URL_RE = re.compile(rf"^https://github\.com/user-attachments/assets/{UUID}$")
# Wide on purpose, so a URL that differs from URL_RE is still read as media, and
# refused, rather than slipping through as neither media nor prose.
ASSET_PREFIX_RE = re.compile(r"(?i)^https?://github\.com/user-attachments/assets/[0-9a-f-]+")
RELEASE_URL_RE = re.compile(r"(?i)/releases/download/")
ARTIFACT_URL_RE = re.compile(r"(?i)/actions/runs/\d+/artifacts/")
URL_TEXT_RE = re.compile(r"(?i)https?://[^\s)>\]]+")
IMAGE_EMBED_RE = re.compile(r"(?i)!\[[^\]]*\]\(\s*<?([^\s)>]+)")
VIDEO_TAG_RE = re.compile(r"<video\b", re.IGNORECASE)
PARAGRAPH_SPLIT_RE = re.compile(r"\n[ \t]*\n")
# Code renders as text, so a URL or a tag inside it can never become a player.
FENCE_RE = re.compile(r"(?ms)^[ \t]*(`{3,}|~{3,})[^\n]*\n.*?(?:^[ \t]*\1[ \t]*$|\Z)")
CODE_SPAN_RE = re.compile(r"`[^`\n]*`")
# A line indented four spaces or a tab, after a blank line, opens a code block.
INDENTED_CODE_RE = re.compile(r"^(?: {4}|\t)")


class Error(Exception):
    """A failure whose message says how to fix it."""


def content_type(name: str, explicit: str | None) -> str:
    if explicit:
        return explicit
    suffix = Path(name).suffix.lower()
    try:
        return TYPE_BY_SUFFIX[suffix]
    except KeyError:
        raise Error(
            f"unknown media type for {name!r}. Fix: pass --type, such as video/mp4."
        ) from None


def check_size(size: int, name: str, media_type: str) -> str | None:
    """Refuse a file the server cannot take, and warn about a video over 10 MB."""
    if size <= 0:
        raise Error(f"{name} is empty. Fix: record or capture it again.")
    if media_type.startswith("video/"):
        if size > VIDEO_BYTES:
            raise Error(
                f"{name} is {size} bytes, over the 100 MB video limit. "
                "Fix: compress it, or cut the demo into shorter clips."
            )
        if size > IMAGE_BYTES:
            return (
                f"{name} is over 10 MB. Some plans cap a video at 10 MB; "
                "the server refuses the upload when yours does. "
                "Fix: compress it if the upload is refused."
            )
        return None
    if size > IMAGE_BYTES:
        raise Error(
            f"{name} is {size} bytes, over the 10 MB image limit. "
            "Fix: scale it down, or capture the state again smaller."
        )
    return None


def is_video_url(url: str) -> bool:
    try:
        return Path(urllib.parse.urlsplit(url).path).suffix.lower() in VIDEO_SUFFIXES
    except ValueError:
        return False


def is_asset_url(url: str) -> bool:
    return bool(ASSET_PREFIX_RE.match(url))


def is_media_url(url: str) -> bool:
    return (
        is_asset_url(url)
        or bool(RELEASE_URL_RE.search(url))
        or bool(ARTIFACT_URL_RE.search(url))
        or is_video_url(url)
    )


def paragraphs(text: str):
    """Yield each paragraph with the line it starts on, ignoring code."""
    text = FENCE_RE.sub(lambda match: "\n" * match.group(0).count("\n"), text)
    start = 0
    for match in PARAGRAPH_SPLIT_RE.finditer(text):
        line = text.count("\n", 0, start) + 1
        yield line, text[start : match.start()]
        start = match.end()
    yield text.count("\n", 0, start) + 1, text[start:]


def check_body(text: str, captures: bool = False) -> list[str]:
    """Report every paragraph whose video would not play in the page."""
    errors: list[str] = []
    for line, paragraph in paragraphs(text):
        # A paragraph opening with an indent is a code block, shown as text.
        if INDENTED_CODE_RE.match(paragraph):
            continue
        stripped = CODE_SPAN_RE.sub("", paragraph).strip()
        if not stripped:
            continue
        # An asset URL carries no type, so an embed may hide the demo as a
        # broken image; only the author can say every embed is a screenshot.
        embeds = [url for url in IMAGE_EMBED_RE.findall(stripped) if is_media_url(url)]
        if embeds and not (captures and all(URL_RE.match(url) for url in embeds)):
            errors.append(
                f"line {line}: an image embed never plays a video, and a release "
                "asset, blob, raw, branch, or CI artifact URL never plays at all. "
                "Fix: put the demo's bare https://github.com/user-attachments/assets/<uuid> "
                "URL alone in its paragraph, or pass --captures when every image "
                "embed is a screenshot."
            )
            continue
        without_images = IMAGE_EMBED_RE.sub("", stripped)
        media = [url for url in URL_TEXT_RE.findall(without_images) if is_media_url(url)]
        if not media and not VIDEO_TAG_RE.search(without_images):
            continue
        # Compare with the paragraph as written: code beside the URL still
        # shares its paragraph, and the page then shows a link.
        if len(media) == 1 and paragraph.strip() == media[0] and URL_RE.match(media[0]):
            continue
        errors.append(
            f"line {line}: this media is not the bare "
            "https://github.com/user-attachments/assets/<uuid> URL alone in its "
            "paragraph, so the demo may not play. Fix: put that URL, lowercase and "
            "as the upload printed it, alone in its paragraph; a release asset, "
            "blob, raw, branch, or CI artifact URL never plays."
        )
    return errors


def validate_url(value: object) -> str:
    if not isinstance(value, str) or not URL_RE.match(value):
        raise Error(
            f"the upload returned {value!r}, not a user attachments URL. "
            "Fix: retry the upload; if it repeats, report the response."
        )
    return value


def upload_url(repository_id: int, name: str, media_type: str) -> str:
    query = urllib.parse.urlencode(
        {"name": name, "content_type": media_type, "repository_id": repository_id}
    )
    return f"{UPLOAD_HOST}/user-attachments/assets?{query}"


def run_gh(arguments: list[str]) -> str:
    try:
        result = subprocess.run(
            ["gh", *arguments], capture_output=True, text=True, check=False
        )
    except FileNotFoundError:
        raise Error(
            "`gh` is not on PATH. Fix: install GitHub CLI, or pass the token in GH_TOKEN."
        ) from None
    if result.returncode != 0:
        detail = (result.stderr or result.stdout).strip()
        raise Error(f"`gh {' '.join(arguments)}` failed: {detail}. Fix: run `gh auth login`.")
    return result.stdout.strip()


def repository_id(repo: str | None) -> int:
    name = repo or run_gh(
        ["repo", "view", "--json", "nameWithOwner", "--jq", ".nameWithOwner"]
    )
    value = run_gh(["api", f"repos/{name}", "--jq", ".id"])
    try:
        return int(value)
    except ValueError:
        raise Error(
            f"`gh api repos/{name}` returned {value!r}, not an id. "
            "Fix: pass --repo owner/name."
        ) from None


def token() -> str:
    for key in ("GH_TOKEN", "GITHUB_TOKEN"):
        value = os.environ.get(key)
        if value:
            return value
    value = run_gh(["auth", "token"])
    if not value:
        raise Error("no token. Fix: run `gh auth login`, or set GH_TOKEN.")
    return value


def http_error(code: int, detail: str, name: str) -> Error:
    """Explain a refused upload by what the reader can do about it."""
    if code == 401:
        return Error(
            f"the upload of {name} was refused (HTTP 401). "
            "Fix: run `gh auth login`, or set GH_TOKEN to a valid token."
        )
    if code == 404:
        return Error(
            f"the upload of {name} got HTTP 404. The endpoint answers 404 when the "
            "token cannot write to the repository, not only when it is missing. "
            "Fix: use a token with write access to this repository, or pass --repo owner/name."
        )
    if code == 422:
        return Error(
            f"the server refused {name} (HTTP 422): {detail}. "
            "Fix: check the media type, the file size, and that the file is a supported image or video."
        )
    if code == 429:
        return Error(
            f"the upload of {name} was rate limited (HTTP 429). "
            "Fix: wait a minute and retry, rather than starting the demo again."
        )
    return Error(
        f"the upload failed with HTTP {code}: {detail}. "
        "Fix: check the token's repo access, the file size, and the media type."
    )


def upload(path: Path, repo: str | None, explicit_type: str | None) -> str:
    if not path.is_file():
        raise Error(f"{path} is not a file. Fix: pass the recorded capture or video.")
    media_type = content_type(path.name, explicit_type)
    size = path.stat().st_size
    warning = check_size(size, path.name, media_type)
    if warning:
        print(f"warning: {warning}", file=sys.stderr)
    headers = {
        "Authorization": f"Bearer {token()}",
        "Accept": "application/vnd.github+json",
        "Content-Type": "application/octet-stream",
        "Content-Length": str(size),
        "User-Agent": "skillstack-attach-media",
    }
    try:
        with path.open("rb") as handle, urllib.request.urlopen(
            urllib.request.Request(
                upload_url(repository_id(repo), path.name, media_type),
                data=handle,
                method="POST",
                headers=headers,
            ),
            timeout=120,
        ) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace").strip()
        raise http_error(exc.code, detail, path.name) from None
    except urllib.error.URLError as exc:
        raise Error(
            f"the upload could not reach the code host: {exc.reason}. "
            "Fix: check the network, then retry."
        ) from None
    url = payload.get("url") if isinstance(payload, dict) else None
    return validate_url(url)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("file", nargs="?", type=Path, help="the capture or video to upload")
    parser.add_argument("--repo", help="owner/name; default: the current repo")
    parser.add_argument("--type", dest="media_type", help="the file's MIME type")
    parser.add_argument("--check-body", type=Path, help="check a PR body file and exit")
    parser.add_argument(
        "--captures",
        action="store_true",
        help="with --check-body: every image embed of an uploaded file is a screenshot",
    )
    arguments = parser.parse_args(argv)

    if arguments.check_body:
        try:
            text = arguments.check_body.read_text(encoding="utf-8")
        except OSError as exc:
            print(
                f"cannot read {arguments.check_body}: {exc}. "
                "Fix: pass the PR body file you wrote.",
                file=sys.stderr,
            )
            return 1
        errors = check_body(text, arguments.captures)
        for error in errors:
            print(error, file=sys.stderr)
        return 1 if errors else 0
    if not arguments.file:
        parser.error("give a file to upload, or --check-body for a PR body")
    try:
        print(upload(arguments.file, arguments.repo, arguments.media_type))
    except Error as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
