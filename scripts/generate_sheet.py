#!/usr/bin/env python3
"""Generate a square PNG grid of every Nerd Fonts glyph on a pure white background.

Usage::

    python scripts/generate_sheet.py                       # all 10 995 icons
    python scripts/generate_sheet.py -o sheet.png
    python scripts/generate_sheet.py --size 4096
    python scripts/generate_sheet.py --namespace fa
    python scripts/generate_sheet.py --sample 256

Each cell is a perfect square.  The canvas is padded so the total image is
also a perfect square.  Only thin border lines separate cells — no labels.
"""

from __future__ import annotations

import argparse
import math
import random
import sys
from pathlib import Path
from typing import Final

ROOT: Final = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from PIL import Image, ImageDraw, ImageFont  # noqa: E402

from nerdicons import icons  # noqa: E402
from nerdicons.core import Icon  # noqa: E402

# ---------------------------------------------------------------------------
# Font discovery
# ---------------------------------------------------------------------------

_FONT_CANDIDATES: Final[list[str]] = [
    "/usr/share/fonts/TTF/JetBrainsMonoNerdFont-Regular.ttf",
    "/usr/share/fonts/TTF/JetBrainsMonoNLNerdFont-Regular.ttf",
    "/usr/share/fonts/FiraCode/FiraCodeNerdFont-Medium.ttf",
    "/usr/share/fonts/TTF/MesloLGLNerdFont-Regular.ttf",
    "/usr/share/fonts/TTF/MesloLGMDZNerdFont-Regular.ttf",
]


def _find_font() -> Path:
    for candidate in _FONT_CANDIDATES:
        p = Path(candidate)
        if p.exists():
            return p
    import subprocess

    result = subprocess.run(
        ["fc-list", "--format=%{file}\n"],
        capture_output=True,
        text=True,
    )
    for line in result.stdout.splitlines():
        line = line.strip()
        if "Nerd" in line and line.lower().endswith(".ttf"):
            return Path(line)
    raise FileNotFoundError("No Nerd Font TTF found. Install one (e.g. ttf-jetbrains-mono-nerd).")


# ---------------------------------------------------------------------------
# Icon selection
# ---------------------------------------------------------------------------


def _pick_icons(namespace: str | None, sample: int | None) -> list[Icon]:
    if namespace:
        if namespace not in icons.namespaces():
            raise ValueError(
                f"Unknown namespace {namespace!r}. Available: {', '.join(icons.namespaces())}"
            )
        pool = [ic for ic in icons if ic.namespace == namespace]
    else:
        pool = list(icons)

    if sample and sample < len(pool):
        random.shuffle(pool)
        pool = pool[:sample]

    pool.sort(key=lambda ic: (ic.namespace, ic.name))
    return pool


# ---------------------------------------------------------------------------
# Core renderer
# ---------------------------------------------------------------------------

#  Visual constants
_BG: Final = (255, 255, 255)  # pure white
_GLYPH: Final = (28, 28, 28)  # near-black
_BORDER: Final = (210, 210, 210)  # light grey cell border


def generate(
    output: Path,
    *,
    namespace: str | None = None,
    sample: int | None = None,
    size: int = 4096,
    seed: int | None = None,
) -> None:
    """Render selected icons to a square PNG at *output*.

    The grid is perfectly square: cols == rows == ⌈√n⌉.
    Icons are centred in their cells; only a 1 px border separates them.
    """
    if seed is not None:
        random.seed(seed)

    selected = _pick_icons(namespace, sample)
    n = len(selected)
    if n == 0:
        raise ValueError("No icons selected.")

    font_path = _find_font()
    print(f"Font  : {font_path}")
    print(f"Icons : {n:,}")

    # -- perfect-square grid --------------------------------------------------
    # Use the same count for cols and rows so the grid is always square.
    cols = math.ceil(math.sqrt(n))
    rows = cols  # square grid — some cells at end are blank

    cell = size // cols  # cell side in pixels (integer)
    canvas = cols * cell  # actual canvas size (may be ≤ size by a few px)

    # -- font: fill ~70 % of the cell height ----------------------------------
    glyph_size = max(6, int(cell * 0.68))
    font = ImageFont.truetype(str(font_path), glyph_size)

    # -- canvas ---------------------------------------------------------------
    img = Image.new("RGB", (canvas, canvas), _BG)
    draw = ImageDraw.Draw(img)

    # -- border lines (draw first, glyphs paint over) -------------------------
    for i in range(cols + 1):
        x = i * cell
        draw.line([(x, 0), (x, canvas)], fill=_BORDER, width=1)
    for i in range(rows + 1):
        y = i * cell
        draw.line([(0, y), (canvas, y)], fill=_BORDER, width=1)

    # -- glyphs centred in each cell ------------------------------------------
    half = cell // 2
    for idx, icon in enumerate(selected):
        col = idx % cols
        row = idx // cols
        cx = col * cell + half
        cy = row * cell + half
        draw.text((cx, cy), icon.glyph, font=font, fill=_GLYPH, anchor="mm")

    # -- save as square PNG ---------------------------------------------------
    output.parent.mkdir(parents=True, exist_ok=True)
    img.save(output, format="PNG", optimize=True)
    size_kb = output.stat().st_size // 1024
    print(f"Saved : {output}  ({canvas}x{canvas} px, {size_kb:,} KB)")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        default=Path("assets/nerdicons_sheet.png"),
        help="output PNG path (default: assets/nerdicons_sheet.png)",
    )
    parser.add_argument(
        "--size",
        type=int,
        default=4096,
        help="canvas side length in pixels (default: 4096)",
    )
    parser.add_argument(
        "--namespace",
        metavar="NS",
        default=None,
        help=f"render one namespace only — choices: {', '.join(icons.namespaces())}",
    )
    parser.add_argument(
        "--sample",
        type=int,
        default=None,
        metavar="N",
        help="randomly sample N icons",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=None,
        help="random seed for reproducible sampling",
    )
    args = parser.parse_args(argv)

    try:
        generate(
            args.output,
            namespace=args.namespace,
            sample=args.sample,
            size=args.size,
            seed=args.seed,
        )
    except (ValueError, FileNotFoundError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
