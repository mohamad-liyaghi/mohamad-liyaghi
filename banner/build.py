#!/usr/bin/env python3
"""Render the profile banner from banner.svg.tmpl + tokens.json.

    python3 banner/build.py                 # writes assets/banner-{dark,light}.png
    python3 banner/build.py --out /tmp/b    # somewhere else, to look first

Every theme in tokens.json becomes banner-<theme>.png, rendered by headless
Chrome at 2x (2400x800) so it stays sharp on retina screens. The README embeds
PNGs because GitHub shows SVGs through <img>, where web fonts never load.

To re-theme: edit the colours or text in tokens.json and run this again.
Needs Google Chrome or Chromium (set CHROME=/path/to/chrome if it is not on
PATH). Standard library only.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zlib
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
WIDTH, HEIGHT, SCALE = 1200, 400, 2

# Dot lattice, the same recipe as the site's OG card: a grid of small dots
# that swell, push outward and shift toward the accent around one lens.
GAP = 24
LENS_X, LENS_Y, LENS_R = 930, 205, 150
# Keep the lattice out from behind the site label in the top-right corner.
QUIET = (880, 30, 1176, 86)  # x0, y0, x1, y1


def hex_rgb(value: str) -> tuple[int, int, int]:
    v = value.lstrip("#")
    return int(v[0:2], 16), int(v[2:4], 16), int(v[4:6], 16)


def lattice(base: str, accent: str) -> str:
    b, a = hex_rgb(base), hex_rgb(accent)
    dots = []
    y = GAP / 2
    while y < HEIGHT:
        x = GAP / 2
        while x < WIDTH:
            if QUIET[0] <= x <= QUIET[2] and QUIET[1] <= y <= QUIET[3]:
                x += GAP
                continue
            dx, dy = x - LENS_X, y - LENS_Y
            d = math.hypot(dx, dy) or 1.0
            # Like the site's hero: full strength beside the name, fading out
            # toward the subtitle so swollen dots never sit under text.
            zone = min(1.0, max(0.0, (HEIGHT * 0.8 - y) / (HEIGHT * 0.2)))
            k = math.exp(-(d * d) / (2 * LENS_R * LENS_R * 0.35)) * zone
            px, py = x + dx / d * k * 14, y + dy / d * k * 14
            r = 1.2 + k * 3.4
            mix = min(1.0, k * 1.15)
            col = "#%02x%02x%02x" % tuple(round(b[i] + (a[i] - b[i]) * mix) for i in range(3))
            dots.append(
                f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{r:.2f}" fill="{col}" '
                f'fill-opacity="{0.6 + 0.4 * k:.2f}"/>'
            )
            x += GAP
        y += GAP
    return "".join(dots)


def font_faces(files: dict[str, str]) -> str:
    rules = []
    for family, rel in files.items():
        path = (HERE / rel).resolve()
        if not path.is_file():
            sys.exit(f"font file missing: {path}")
        rules.append(
            f'@font-face {{ font-family: "{family}"; src: url("{path.as_uri()}") format("woff2"); '
            "font-weight: 200 900; font-stretch: 75% 125%; font-display: block; }"
        )
    return "\n    ".join(rules)


def fill(template: str, values: dict[str, str]) -> str:
    def sub(m: re.Match[str]) -> str:
        raw, key = m.group(1) is not None, m.group(1) or m.group(2)
        if key not in values:
            sys.exit(f"template uses {key!r} but build.py/tokens.json has no value for it")
        return values[key] if raw else escape(values[key], quote=True)

    # Comments may mention the placeholder syntax; leave them alone.
    parts = re.split(r"(<!--.*?-->)", template, flags=re.S)
    return "".join(
        p if p.startswith("<!--") else re.sub(r"\{\{\{(\w+)\}\}\}|\{\{(\w+)\}\}", sub, p)
        for p in parts
    )


def find_chrome() -> str:
    for c in [os.environ.get("CHROME", ""), "google-chrome", "google-chrome-stable",
              "chromium", "chromium-browser", "chrome",
              "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"]:
        if c and (shutil.which(c) or Path(c).is_file()):
            return shutil.which(c) or c
    sys.exit("Chrome not found; set CHROME=/path/to/chrome")


def render(chrome: str, svg: Path, png: Path) -> None:
    with tempfile.TemporaryDirectory() as profile:
        subprocess.run(
            [
                chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                "--no-first-run", "--no-default-browser-check", f"--user-data-dir={profile}",
                "--allow-file-access-from-files",
                f"--window-size={WIDTH},{HEIGHT}", f"--force-device-scale-factor={SCALE}",
                "--default-background-color=00000000",  # keeps the rounded corners clear
                "--virtual-time-budget=5000",  # lets the font load before the shot
                "--run-all-compositor-stages-before-draw",  # no half-painted tiles
                f"--screenshot={png}", svg.as_uri(),
            ],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=90,
        )


def png_pixels(path: Path) -> tuple[int, list[bytearray]]:
    """Decode an 8-bit RGB/RGBA non-interlaced PNG (what Chrome writes)."""
    data, pos, idat, width = path.read_bytes(), 8, b"", 0
    bpp = 4
    while pos < len(data):
        n = int.from_bytes(data[pos:pos + 4], "big")
        kind, body = data[pos + 4:pos + 8], data[pos + 8:pos + 8 + n]
        if kind == b"IHDR":
            width, bpp = int.from_bytes(body[:4], "big"), {2: 3, 6: 4}[body[9]]
        elif kind == b"IDAT":
            idat += body
        pos += 12 + n
    raw, stride, rows, prev, i = zlib.decompress(idat), width * bpp, [], bytearray(width * bpp), 0
    while i < len(raw):
        f, line = raw[i], bytearray(raw[i + 1:i + 1 + stride])
        i += 1 + stride
        for x in range(stride):
            a = line[x - bpp] if x >= bpp else 0
            b, c = prev[x], prev[x - bpp] if x >= bpp else 0
            if f == 1: line[x] = (line[x] + a) & 255
            elif f == 2: line[x] = (line[x] + b) & 255
            elif f == 3: line[x] = (line[x] + (a + b) // 2) & 255
            elif f == 4:
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                line[x] = (line[x] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        rows.append(line)
        prev = line
    return bpp, rows


def looks_complete(png: Path, background: str) -> bool:
    """Spot-check that the card was fully painted: transparent corner, and
    plain background along the bottom edge where nothing else is drawn."""
    bpp, rows = png_pixels(png)
    bg = hex_rgb(background)
    h, w = len(rows), len(rows[0]) // bpp
    if bpp == 4 and rows[0][3] != 0:
        return False
    for fx in (0.05, 0.35, 0.65, 0.95):
        x = int(w * fx) * bpp
        px = tuple(rows[h - 6][x:x + 3])
        if max(abs(px[i] - bg[i]) for i in range(3)) > 40:
            return False
    return True


def main() -> None:
    ap = argparse.ArgumentParser(description="Render the profile banner PNGs.")
    ap.add_argument("--out", type=Path, default=ROOT / "assets", help="output directory")
    ap.add_argument("--keep-svg", action="store_true", help="also write the filled SVGs")
    args = ap.parse_args()

    tokens = json.loads((HERE / "tokens.json").read_text(encoding="utf-8"))
    template = (HERE / "banner.svg.tmpl").read_text(encoding="utf-8")
    chrome = find_chrome()
    args.out.mkdir(parents=True, exist_ok=True)

    shared = {
        **tokens["content"],
        "width": str(WIDTH), "height": str(HEIGHT),
        "width_inner": str(WIDTH - 1), "height_inner": str(HEIGHT - 1),
        "font_faces": font_faces(tokens["fonts"]["files"]),
        "font_display": tokens["fonts"]["display"],
        "font_body": tokens["fonts"]["body"],
    }
    with tempfile.TemporaryDirectory() as tmp:
        for theme, colors in tokens["themes"].items():
            values = {**shared, **colors, "lattice": lattice(colors["line_strong"], colors["accent"])}
            svg = (args.out if args.keep_svg else Path(tmp)) / f"banner-{theme}.svg"
            png = args.out / f"banner-{theme}.png"
            svg.write_text(fill(template, values), encoding="utf-8")
            for attempt in range(3):
                render(chrome, svg, png)
                if looks_complete(png, colors["background"]):
                    break
                print(f"  {png.name}: incomplete paint, rendering again")
            else:
                sys.exit(f"{png.name} still looks incomplete after 3 renders")
            print(f"{png}  {png.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
