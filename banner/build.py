#!/usr/bin/env python3
"""Render the profile banner from banner.svg.tmpl + tokens.json.

    python3 banner/build.py                 # writes assets/banner-{dark,light}.png
    python3 banner/build.py --out /tmp/b    # somewhere else, to look first

Each theme in tokens.json becomes banner-<theme>.svg (kept next to the PNG
for reference) and banner-<theme>.png, rendered by headless Chrome at 2x
(2400x600) so it stays sharp on retina screens. The README embeds the PNGs
because GitHub shows SVGs through <img>, where web fonts never load.

Needs Google Chrome or Chromium; set CHROME=/path/to/chrome if it is not on
PATH. Standard library only.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
WIDTH, HEIGHT, SCALE = 1200, 300, 2


def find_chrome() -> str:
    candidates = [os.environ.get("CHROME", "")] + [
        "google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome",
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    ]
    for c in candidates:
        if c and (shutil.which(c) or Path(c).is_file()):
            return shutil.which(c) or c
    sys.exit("Chrome not found; set CHROME=/path/to/chrome")


def fill(template: str, values: dict[str, str]) -> str:
    def sub(m: re.Match[str]) -> str:
        key = m.group(1)
        if key not in values:
            sys.exit(f"template uses {{{{{key}}}}} but tokens.json has no value for it")
        return escape(values[key], quote=True)

    return re.sub(r"\{\{(\w+)\}\}", sub, template)


def render(chrome: str, svg: Path, png: Path) -> None:
    with tempfile.TemporaryDirectory() as profile:
        subprocess.run(
            [
                chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                "--no-first-run", "--no-default-browser-check", f"--user-data-dir={profile}",
                f"--window-size={WIDTH},{HEIGHT}", f"--force-device-scale-factor={SCALE}",
                "--default-background-color=00000000",  # keep the rounded corners clear
                "--virtual-time-budget=10000",  # time for the web fonts to arrive
                f"--screenshot={png}", svg.as_uri(),
            ],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=90,
        )


def main() -> None:
    ap = argparse.ArgumentParser(description="Render the profile banner PNGs.")
    ap.add_argument("--out", type=Path, default=ROOT / "assets", help="output directory")
    args = ap.parse_args()

    tokens = json.loads((HERE / "tokens.json").read_text(encoding="utf-8"))
    template = (HERE / "banner.svg.tmpl").read_text(encoding="utf-8")
    chrome = find_chrome()
    args.out.mkdir(parents=True, exist_ok=True)

    content = tokens["content"]
    fonts = tokens["fonts"]
    for theme, colors in tokens["themes"].items():
        values = {
            **colors,
            **content,
            "site_upper": content["site"].upper(),
            "font_stylesheet": fonts["stylesheet"],
            "font_display": fonts["display"],
            "font_sans": fonts["sans"],
            "font_mono": fonts["mono"],
        }
        svg = args.out / f"banner-{theme}.svg"
        png = args.out / f"banner-{theme}.png"
        svg.write_text(fill(template, values), encoding="utf-8")
        render(chrome, svg, png)
        print(f"{png.relative_to(ROOT) if png.is_relative_to(ROOT) else png}  {png.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
