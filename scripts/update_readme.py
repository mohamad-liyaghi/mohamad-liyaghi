#!/usr/bin/env python3
"""Refresh the generated parts of README.md.

* The block between <!-- MEDIUM:START --> and <!-- MEDIUM:END --> gets the
  newest articles from the site's archive, src/data/articles.json in
  mohamad-liyaghi/mohamad-liyaghi.github.io. That file is the one source for
  the site, both résumés and this README; the site's Monday job merges the
  Medium feed into it at 06:00 UTC. Nothing here reads Medium itself.
* Every "[repo](https://github.com/mohamad-liyaghi/<repo>) · ★ N" gets its
  current star count from the GitHub API.
* Any known site host that is not the current one (content.site in
  banner/tokens.json) is rewritten to the current one, so a domain move is
  one line in tokens.json plus `python3 banner/build.py` for the PNGs.

Standard library only. Each source is optional: if a fetch or parse fails,
that part of the README is left exactly as it was and the script still
exits 0, so a flaky feed never breaks the profile or the workflow.
"""

from __future__ import annotations

import json
import os
import re
import sys
import urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
README = ROOT / "README.md"
TOKENS = ROOT / "banner" / "tokens.json"
OWNER = "mohamad-liyaghi"
# The contents API, not raw.githubusercontent.com: raw is cached for minutes,
# and this runs right after the site's job commits.
ARCHIVE_URL = (
    f"https://api.github.com/repos/{OWNER}/{OWNER}.github.io/contents/src/data/articles.json?ref=main"
)
# For a local dry run against a copy of the archive.
ARCHIVE_FILE = os.environ.get("ARTICLES_FILE")
POSTS = 5
# Only links to the owner's own posts make it into the README.
POST_LINK_RE = re.compile(r"^https://medium\.com/@el_mohamad/[a-z0-9-]+$")
# Every host the site has lived at; the current one comes from tokens.json.
KNOWN_HOSTS = ("mohamad-liyaghi.ir", "elmohamad.dev")
TIMEOUT = 20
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


def md_escape(text: str) -> str:
    text = " ".join(text.split())
    return re.sub(r"([\\\[\]*_`<>|])", r"\\\1", text)


def github_headers(accept: str) -> dict[str, str]:
    headers = {"Accept": accept, "User-Agent": f"{OWNER}-readme"}
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def medium_block() -> str | None:
    try:
        if ARCHIVE_FILE:
            raw = Path(ARCHIVE_FILE).read_bytes()
        else:
            raw = fetch(ARCHIVE_URL, github_headers("application/vnd.github.raw+json"))
        items = json.loads(raw)["items"]
        if not isinstance(items, list):
            raise ValueError("items is not a list")
    except Exception as exc:  # network, HTTP or JSON error
        warn(f"Article archive unavailable, keeping the current list ({exc})")
        return None

    posts = []
    for item in items:
        if not isinstance(item, dict):
            continue
        title, link, day = (str(item.get(k) or "").strip() for k in ("title", "href", "date"))
        if not (title and link and day):
            continue
        if not POST_LINK_RE.match(link):
            warn(f"Skipping an article with an unexpected link: {link!r}")
            continue
        try:
            when = date.fromisoformat(day)
        except ValueError:
            continue
        posts.append((when, str(item.get("id") or ""), title, link))

    if len(posts) < POSTS:
        warn(f"The archive had {len(posts)} usable articles, keeping the current list")
        return None

    # The site's order: newest first, ties by id.
    posts.sort(key=lambda p: p[1])
    posts.sort(key=lambda p: p[0], reverse=True)
    lines = [
        f"- [{md_escape(title)}]({link}) · {when:%b} {when.day}, {when:%Y}"
        for when, _, title, link in posts[:POSTS]
    ]
    return "\n".join(lines)


def star_count(repo: str) -> int | None:
    try:
        data = json.loads(fetch(f"https://api.github.com/repos/{OWNER}/{repo}", github_headers("application/vnd.github+json")))
        return int(data["stargazers_count"])
    except Exception as exc:
        warn(f"Could not read stars for {repo}, keeping the current count ({exc})")
        return None


def current_host() -> str | None:
    try:
        host = json.loads(TOKENS.read_text(encoding="utf-8"))["content"]["site"].strip()
    except Exception as exc:
        warn(f"Could not read content.site from {TOKENS.name}, leaving hosts alone ({exc})")
        return None
    if host not in KNOWN_HOSTS:
        warn(f"content.site {host!r} is not in KNOWN_HOSTS, leaving hosts alone")
        return None
    return host


def stamp_host(text: str, host: str) -> str:
    """Rewrite every other known host, as https://host and as bare text."""
    for old in KNOWN_HOSTS:
        if old != host:
            text = re.sub(r"(?<![\w.-])" + re.escape(old) + r"(?![\w-])", host, text)
    return text


def main() -> int:
    text = original = README.read_text(encoding="utf-8")

    host = current_host()
    if host is not None:
        text = stamp_host(text, host)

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
