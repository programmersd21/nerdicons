#!/usr/bin/env python3
"""Generate nerdicons from a pinned Nerd Fonts ``glyphnames.json`` snapshot.

Usage::

    python generator/generate.py              # generate from checked-in snapshot
    python generator/generate.py --refresh    # fetch pinned upstream first
    python generator/generate.py --check      # verify generated files are current
"""

from __future__ import annotations

import argparse
import filecmp
import hashlib
import logging
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path
from typing import Final

ROOT: Final = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from generator.codegen import emit_docs, emit_package  # noqa: E402
from generator.parser import parse  # noqa: E402

PINNED_VERSION: Final = "v3.5.0"
UPSTREAM_URL: Final = (
    f"https://raw.githubusercontent.com/ryanoasis/nerd-fonts/{PINNED_VERSION}/glyphnames.json"
)
DEFAULT_SOURCE: Final = ROOT / "assets" / "glyphnames.json"

log: Final = logging.getLogger(__name__)


def _fetch(destination: Path) -> None:
    """Download the pinned upstream snapshot to *destination*."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    log.info("Fetching %s", UPSTREAM_URL)
    with urllib.request.urlopen(UPSTREAM_URL) as response, destination.open("wb") as fh:
        shutil.copyfileobj(response, fh)
    log.info("Wrote %s", destination)


def _format_generated_python() -> None:
    """Apply Ruff's formatter to generated modules when Ruff is installed."""
    ruff = shutil.which("ruff")
    if ruff is None:
        log.debug("Ruff not found — skipping format step")
        return
    generated = [str(p) for p in (ROOT / "src" / "nerdicons").glob("*.py")]
    log.info("Formatting %d files with ruff", len(generated))
    subprocess.run([ruff, "format", *generated], check=True, cwd=ROOT)


def _dirs_equal(a: Path, b: Path) -> bool:
    """Return ``True`` if every file under *a* matches the corresponding file in *b*."""
    cmp = filecmp.dircmp(a, b)
    if cmp.left_only or cmp.right_only or cmp.diff_files:
        return False
    return all(_dirs_equal(a / sub, b / sub) for sub in cmp.common_dirs)


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--refresh",
        action="store_true",
        help="fetch the pinned upstream snapshot first",
    )
    parser.add_argument(
        "--source", type=Path, default=DEFAULT_SOURCE, help="path to glyphnames.json input"
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="verify generated files are up-to-date (CI mode)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="generate into a tempdir and report only",
    )
    parser.add_argument("-v", "--verbose", action="store_true", help="enable debug logging")
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(levelname)s: %(message)s",
    )

    source: Path = args.source
    if args.refresh:
        _fetch(source)

    if not source.exists():
        log.error("Source file not found: %s", source)
        return 1

    metadata, glyphs = parse(source)
    checksum = hashlib.sha256(source.read_bytes()).hexdigest()

    if args.check or args.dry_run:
        with tempfile.TemporaryDirectory(prefix="nerdicons-") as tmpdir:
            tmp = Path(tmpdir)
            emit_package(tmp / "src" / "nerdicons", metadata, glyphs, checksum)
            emit_docs(tmp / "docs", glyphs, {"upstream_version": metadata["version"]})

            pkg_ok = _dirs_equal(tmp / "src" / "nerdicons", ROOT / "src" / "nerdicons")
            docs_ok = _dirs_equal(tmp / "docs", ROOT / "docs")

            if pkg_ok and docs_ok:
                log.info("Generated files are up-to-date.")
                return 0
            else:
                log.error("Generated files are out of date. Run: python generator/generate.py")
                return 1

    manifest = emit_package(ROOT / "src" / "nerdicons", metadata, glyphs, checksum)
    emit_docs(ROOT / "docs", glyphs, manifest)
    _format_generated_python()

    total = manifest["total_icon_count"]
    version = manifest["upstream_version"]
    log.info("Generated %s icons from Nerd Fonts %s.", total, version)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
