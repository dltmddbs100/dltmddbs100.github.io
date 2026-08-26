#!/usr/bin/env python3
"""Generate publication thumbnails from paper PDFs.

Default: render page 1 at 150 DPI and crop the top 48% — for a two-column NLP paper
that is the title, authors, abstract, and the page-1 teaser figure when there is one.

Per-paper overrides live in tools/data/thumb_overrides.json:

    {"clear": {"page": 3, "box": [0.06, 0.10, 0.94, 0.46]}}

`box` is [x0, y0, x1, y1] in fractional page coordinates, origin top-left.

Papers with no pdf_url (or whose PDF can't be downloaded or rendered) get a neutral
placeholder. The placeholder text is a short name pulled from the title when it starts
with one (e.g. "SALT: Sample-Adaptive..." -> SALT), falling back to initials
otherwise.

Usage:
    python3 tools/make_thumbs.py                # only missing thumbnails
    python3 tools/make_thumbs.py --force        # regenerate everything
    python3 tools/make_thumbs.py --force clear  # regenerate one paper
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import requests
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "tools" / "data"
CACHE = ROOT / "tools" / "cache"
OUT = ROOT / "images" / "pub"

THUMB_SIZE = (800, 600)
RENDER_DPI = 150
DEFAULT_BOX = (0.0, 0.0, 1.0, 0.48)
USER_AGENT = "Mozilla/5.0 (compatible; homepage-thumbnailer/1.0)"


def fetch_pdf(key: str, url: str) -> Path | None:
    CACHE.mkdir(parents=True, exist_ok=True)
    path = CACHE / f"{key}.pdf"
    if path.is_file() and path.stat().st_size > 1000:
        return path
    try:
        response = requests.get(url, timeout=60, headers={"User-Agent": USER_AGENT})
        response.raise_for_status()
    except Exception as exc:  # noqa: BLE001 - report and continue with a placeholder
        print(f"  ! {key}: download failed ({exc})")
        return None
    if not response.content.startswith(b"%PDF-"):
        print(f"  ! {key}: {url} did not return a PDF")
        return None
    try:
        path.write_bytes(response.content)
    except OSError as exc:
        print(f"  ! {key}: could not write PDF to cache ({exc})")
        return None
    return path


def render_page(pdf: Path, page: int) -> Image.Image | None:
    """Render one page to a PIL image using poppler's pdftoppm."""
    with tempfile.TemporaryDirectory() as tmp:
        prefix = Path(tmp) / "page"
        cmd = [
            "pdftoppm", "-png", "-r", str(RENDER_DPI),
            "-f", str(page), "-l", str(page),
            str(pdf), str(prefix),
        ]
        try:
            result = subprocess.run(cmd, capture_output=True)
        except OSError as exc:
            print(f"  ! pdftoppm could not be run: {exc}")
            return None
        if result.returncode != 0:
            print(f"  ! pdftoppm failed: {result.stderr.decode(errors='replace').strip()}")
            return None
        pngs = sorted(Path(tmp).glob("page*.png"))
        if not pngs:
            return None
        try:
            with Image.open(pngs[0]) as img:
                return img.convert("RGB").copy()
        except OSError as exc:
            print(f"  ! could not read rendered page: {exc}")
            return None


def crop_fractional(img: Image.Image, box: tuple[float, float, float, float]) -> Image.Image:
    width, height = img.size
    x0, y0, x1, y1 = box
    return img.crop((int(x0 * width), int(y0 * height), int(x1 * width), int(y1 * height)))


def letterbox(img: Image.Image, size: tuple[int, int]) -> Image.Image:
    """Fit into `size` on a white background without distorting the aspect ratio."""
    canvas = Image.new("RGB", size, "white")
    fitted = img.copy()
    fitted.thumbnail(size, Image.Resampling.LANCZOS)
    canvas.paste(fitted, ((size[0] - fitted.width) // 2, (size[1] - fitted.height) // 2))
    return canvas


SHORT_NAME_RE = re.compile(r"^([A-Za-z][A-Za-z0-9\-]{1,14}):\s")


def placeholder_text(title: str) -> str:
    """A short name if the title reads like "NAME: Description...", else initials."""
    match = SHORT_NAME_RE.match(title)
    if match:
        return match.group(1).upper()
    return "".join(word[0] for word in title.split()[:3] if word[0].isalpha()).upper()


def placeholder(title: str) -> Image.Image:
    img = Image.new("RGB", THUMB_SIZE, "#f0f0f0")
    draw = ImageDraw.Draw(img)
    text = placeholder_text(title)

    margin = 60
    max_width = THUMB_SIZE[0] - 2 * margin
    max_height = THUMB_SIZE[1] - 2 * margin
    size = 160
    font = None
    while size > 10:
        try:
            font = ImageFont.truetype("DejaVuSans-Bold.ttf", size)
        except OSError:
            font = ImageFont.load_default()
            break
        bbox = draw.textbbox((0, 0), text, font=font)
        if bbox[2] - bbox[0] <= max_width and bbox[3] - bbox[1] <= max_height:
            break
        size -= 4

    bbox = draw.textbbox((0, 0), text, font=font)
    draw.text(
        ((THUMB_SIZE[0] - bbox[2] + bbox[0]) / 2, (THUMB_SIZE[1] - bbox[3] + bbox[1]) / 2),
        text, fill="#b0b0b0", font=font,
    )
    return img


def build_thumb(pub: dict, overrides: dict, have_pdftoppm: bool) -> Image.Image:
    key = pub["key"]
    if not pub.get("pdf_url"):
        print(f"  · {key}: no pdf_url, using placeholder")
        return placeholder(pub["title"])

    if not have_pdftoppm:
        return placeholder(pub["title"])

    pdf = fetch_pdf(key, pub["pdf_url"])
    if pdf is None:
        return placeholder(pub["title"])

    override = overrides.get(key, {})
    page = override.get("page", 1)
    box = tuple(override.get("box", DEFAULT_BOX))

    rendered = render_page(pdf, page)
    if rendered is None:
        return placeholder(pub["title"])

    return letterbox(crop_fractional(rendered, box), THUMB_SIZE)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--force", nargs="*", metavar="KEY",
        help="regenerate: no keys = all, one or more keys = just those",
    )
    args = parser.parse_args()

    pubs = json.loads((DATA / "publications.json").read_text(encoding="utf-8"))
    overrides = json.loads((DATA / "thumb_overrides.json").read_text(encoding="utf-8"))
    OUT.mkdir(parents=True, exist_ok=True)

    if args.force is None:
        forced = set()
        force_all = False
    elif args.force:
        forced = set(args.force)
        force_all = False
    else:
        forced = set()
        force_all = True

    known = {p["key"] for p in pubs}
    unknown = forced - known
    if unknown:
        print(f"unknown keys: {sorted(unknown)}", file=sys.stderr)
        return 1

    have_pdftoppm = shutil.which("pdftoppm") is not None
    if not have_pdftoppm:
        print(
            "! pdftoppm not found on PATH (install poppler-utils to render real "
            "thumbnails) — every paper will fall back to a placeholder"
        )

    for pub in pubs:
        key = pub["key"]
        target = OUT / f"{key}.png"
        if target.is_file() and not force_all and key not in forced:
            continue
        print(f"==> {key}")
        try:
            thumb = build_thumb(pub, overrides, have_pdftoppm)
        except Exception as exc:  # noqa: BLE001 - keep the whole run alive per paper
            print(f"  ! {key}: unexpected error ({exc}); using placeholder")
            thumb = placeholder(pub["title"])
        thumb.save(target)

    print(f"thumbnails in {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
