#!/usr/bin/env python3
"""Refresh the generated parts of README.md.

* The block between <!-- MEDIUM:START --> and <!-- MEDIUM:END --> gets the
  newest posts from the Medium RSS feed.
* Every "[repo](https://github.com/mohamad-liyaghi/<repo>) · ★ N" gets its
  current star count from the GitHub API.

Standard library only. Each source is optional: if a fetch or parse fails,
that part of the README is left exactly as it was and the script still
exits 0, so a flaky feed never breaks the profile or the workflow.
"""

from __future__ import annotations

import email.utils
import json
import os
import re
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

README = Path(__file__).resolve().parent.parent / "README.md"
FEED_URL = "https://medium.com/feed/@el_mohamad"
OWNER = "mohamad-liyaghi"
POSTS = 6
TIMEOUT = 20
# Medium answers 403 to the default urllib agent.
BROWSER_UA = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
)
START, END = "<!-- MEDIUM:START -->", "<!-- MEDIUM:END -->"
STAR_RE = re.compile(
    r"(\(https://github\.com/" + re.escape(OWNER) + r"/([A-Za-z0-9_.-]+)\)\*\* · ★ )(\d+)"
)


def warn(msg: str) -> None:
    # Shows up as an annotation on the Actions run.
    print(f"::warning::{msg}", file=sys.stderr)


def fetch(url: str, headers: dict[str, str]) -> bytes:
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
        return resp.read()


def clean_link(link: str) -> str:
    """Drop Medium's ?source=rss-... tracking and any fragment."""
    parts = urllib.parse.urlsplit(link.strip())
    return urllib.parse.urlunsplit((parts.scheme, parts.netloc, parts.path, "", ""))


def md_escape(text: str) -> str:
    text = " ".join(text.split())
    return re.sub(r"([\\\[\]*_`<>|])", r"\\\1", text)


def medium_block() -> str | None:
    try:
        root = ET.fromstring(fetch(FEED_URL, {"User-Agent": BROWSER_UA}))
    except Exception as exc:  # network, HTTP or XML error
        warn(f"Medium feed unavailable, keeping the current list ({exc})")
        return None

    posts = []
    for item in root.iter("item"):
        title, link, date = (item.findtext(k) or "" for k in ("title", "link", "pubDate"))
        if not (title.strip() and link.strip() and date.strip()):
            continue
        try:
            when = email.utils.parsedate_to_datetime(date)
        except (TypeError, ValueError):
            continue
        posts.append((when, title, clean_link(link)))

    if not posts:
        warn("Medium feed had no usable posts, keeping the current list")
        return None

    posts.sort(key=lambda p: p[0], reverse=True)
    lines = [
        f"- [{md_escape(title)}]({link}) · {when:%b} {when.day}, {when:%Y}"
        for when, title, link in posts[:POSTS]
    ]
    return "\n".join(lines)


def star_count(repo: str) -> int | None:
    headers = {"Accept": "application/vnd.github+json", "User-Agent": f"{OWNER}-readme"}
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    try:
        data = json.loads(fetch(f"https://api.github.com/repos/{OWNER}/{repo}", headers))
        return int(data["stargazers_count"])
    except Exception as exc:
        warn(f"Could not read stars for {repo}, keeping the current count ({exc})")
        return None


def main() -> int:
    text = original = README.read_text(encoding="utf-8")

    block = medium_block()
    if block is not None:
        pattern = re.compile(re.escape(START) + r".*?" + re.escape(END), re.S)
        if pattern.search(text):
            text = pattern.sub(lambda _: f"{START}\n{block}\n{END}", text, count=1)
        else:
            warn("MEDIUM markers not found in README.md")

    cache: dict[str, int | None] = {}

    def stars(match: re.Match[str]) -> str:
        repo = match.group(2)
        if repo not in cache:
            cache[repo] = star_count(repo)
        count = cache[repo]
        return match.group(1) + (str(count) if count is not None else match.group(3))

    text = STAR_RE.sub(stars, text)

    if text != original:
        README.write_text(text, encoding="utf-8")
        print("README.md updated")
    else:
        print("README.md already current")
    return 0


if __name__ == "__main__":
    sys.exit(main())
