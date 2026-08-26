#!/usr/bin/env python3
"""Build the site's favicons from the Libra mark.

The artwork is a raster (images/icons-libra.png), so every output is a resample
of it — there is no vector master to keep in sync. What this script owns is the
framing: how much air sits around the mark, and what ground it gets composited
onto. Re-run it after replacing the source image.

    python3 tools/make_favicon.py
"""

from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "images" / "icons-libra.png"

# A tab favicon is tiny, so the mark is given almost the whole square. iOS draws
# its own rounded-rect mask and sits the icon among others with generous
# padding, so that one is inset further to match.
MARGIN = 0.04
TOUCH_MARGIN = 0.14

# iOS composites a transparent icon onto black, which would lose the mark's dark
# end of the gradient. Give it a ground of its own.
TOUCH_BG = (255, 255, 255)

ICO_SIZES = [(16, 16), (32, 32), (48, 48)]


def render(size: int, margin: float, background: tuple[int, int, int] | None) -> Image.Image:
    """The mark, trimmed of its transparent border and centred in a square.

    Trimming first means the framing below is measured against the artwork
    itself rather than whatever padding the source file happened to carry.
    """
    with Image.open(SOURCE) as src:
        mark = src.convert("RGBA")
        mark = mark.crop(mark.getbbox())

    span = round(size * (1 - 2 * margin))
    scale = span / max(mark.size)
    fitted = mark.resize(
        (max(1, round(mark.width * scale)), max(1, round(mark.height * scale))),
        Image.LANCZOS,
    )

    out = Image.new("RGBA", (size, size), background + (255,) if background else (0, 0, 0, 0))
    out.alpha_composite(fitted, ((size - fitted.width) // 2, (size - fitted.height) // 2))
    return out


def main() -> None:
    icon = render(96, MARGIN, None)
    icon.save(ROOT / "favicon.png", optimize=True)
    print("wrote favicon.png")

    # Pillow derives the smaller frames from the one image it is handed.
    icon.save(ROOT / "favicon.ico", sizes=ICO_SIZES)
    print("wrote favicon.ico")

    render(180, TOUCH_MARGIN, TOUCH_BG).convert("RGB").save(
        ROOT / "apple-touch-icon.png", optimize=True
    )
    print("wrote apple-touch-icon.png")


if __name__ == "__main__":
    main()
