"""Command-line interface for nerdicons.

Provides subcommands for searching, browsing, copying, and inspecting
Nerd Fonts glyphs.  Respects the ``NO_COLOR`` environment variable
(see https://no-color.org/).
"""

from __future__ import annotations

import argparse
import json as json_mod
import os
import shutil
import sys
from collections.abc import Callable
from typing import Any, cast

from . import __version__
from ._tui import copy_to_clipboard
from ._tui import run as _run_tui
from .core import Icon
from .icons import MANIFEST, icons

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

MANIFEST_COUNTS: dict[str, int] = cast(dict[str, int], MANIFEST["namespace_counts"])

_EXIT_OK = 0
_EXIT_ERR = 1
_EXIT_NOT_FOUND = 2


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _reference(icon: Icon) -> str:
    """Return the Python attribute path for *icon*."""
    return f"icons.{icon.namespace}.{icon.name}"


def _use_color() -> bool:
    """Return ``True`` unless ``NO_COLOR`` is set or stdout is not a TTY."""
    if os.environ.get("NO_COLOR"):
        return False
    return hasattr(sys.stdout, "isatty") and sys.stdout.isatty()


def _search_matches(query: str, limit: int = 10) -> list[Icon]:
    return list(icons.search(query, limit=limit)) if query else []


def _search_wrapper(query: str) -> list[Icon]:
    """Wrapper for _search_matches to use as search_fn in TUI."""
    return _search_matches(query)


def _format_icon(icon: Icon, fmt: str) -> str:
    """Apply a user-supplied format template to *icon*.

    Supported placeholders: ``{glyph}``, ``{name}``, ``{namespace}``,
    ``{codepoint}``, ``{unicode}``, ``{icon_set}``, ``{ref}``.
    """
    return fmt.format(
        glyph=icon.glyph,
        name=icon.name,
        namespace=icon.namespace,
        codepoint=icon.codepoint,
        unicode=icon.unicode(),
        icon_set=icon.icon_set,
        ref=_reference(icon),
    )


def _icon_to_dict(icon: Icon) -> dict[str, str]:
    return {
        "name": icon.name,
        "namespace": icon.namespace,
        "glyph": icon.glyph,
        "codepoint": icon.codepoint,
        "unicode": icon.unicode(),
        "icon_set": icon.icon_set,
        "ref": _reference(icon),
    }


# ---------------------------------------------------------------------------
# Subcommand handlers
# ---------------------------------------------------------------------------


def _cmd_search(args: Any) -> int:
    results = icons.search(args.query, limit=args.limit)
    if args.json:
        print(json_mod.dumps([_icon_to_dict(icon) for icon in results], indent=2))
        return _EXIT_OK
    fmt = args.format or "{glyph}  {ref}  {codepoint}  ({icon_set})"
    for icon in results:
        print(_format_icon(icon, fmt))
    return _EXIT_OK


def _cmd_get(args: Any) -> int:
    from .core import IconNotFoundError

    try:
        icon = icons.get(args.query)
    except IconNotFoundError:
        print(f"No icon matches {args.query!r}", file=sys.stderr)
        return _EXIT_NOT_FOUND
    if args.json:
        print(json_mod.dumps(_icon_to_dict(icon), indent=2))
    else:
        fmt = args.format or "{glyph}  {ref}  {codepoint}  ({icon_set})"
        print(_format_icon(icon, fmt))
    return _EXIT_OK


def _cmd_browse(args: Any) -> int:
    return _run_tui(args.query, _search_wrapper)


def _cmd_copy(args: Any) -> int:
    results = icons.search(args.query, limit=1)
    if not results:
        print(f"No icon matches {args.query!r}", file=sys.stderr)
        return _EXIT_NOT_FOUND
    icon = results[0]
    if not copy_to_clipboard(icon.glyph):
        print(
            "No supported clipboard utility found (tried wl-copy, pbcopy, xclip).",
            file=sys.stderr,
        )
        return _EXIT_ERR
    print(f"Copied {icon.glyph} ({_reference(icon)})")
    return _EXIT_OK


def _cmd_stats(_args: Any) -> int:
    total = cast(int, MANIFEST["total_icon_count"])
    version = cast(str, MANIFEST["upstream_version"])
    print(f"Nerd Fonts {version}: {total:,} icons")
    print()
    for namespace, count in sorted(MANIFEST_COUNTS.items(), key=lambda kv: -kv[1]):
        bar = "█" * max(1, count * 40 // max(MANIFEST_COUNTS.values())) if _use_color() else ""
        print(f"  {namespace:14s} {count:>5,}  {bar}")
    return _EXIT_OK


def _cmd_doctor(_args: Any) -> int:
    version = cast(str, MANIFEST["upstream_version"])
    total = cast(int, MANIFEST["total_icon_count"])
    checksum = cast(str, MANIFEST["source_sha256"])

    print(f"nerdicons {__version__}")
    print(f"Nerd Fonts upstream: {version}")
    print(f"Local icons: {total:,}")
    print(f"Source SHA-256: {checksum[:16]}…")
    print()

    # Terminal font check
    print("Render test (expect glyphs, not boxes):")
    print(f"  {icons.cod.github}  cod.github")
    print(f"  {icons.fa.github}  fa.github")
    print(f"  {icons.weather.day_sunny}  weather.day_sunny")
    print()

    # Clipboard check
    clipboard_tools = ["wl-copy", "pbcopy", "xclip"]
    found = [tool for tool in clipboard_tools if shutil.which(tool)]
    if found:
        print(f"Clipboard: {', '.join(found)}")
    else:
        print("Clipboard: none found (copy command will not work)")

    # Terminal info
    term = os.environ.get("TERM", "(unset)")
    colorterm = os.environ.get("COLORTERM", "(unset)")
    no_color = "yes" if os.environ.get("NO_COLOR") else "no"
    print(f"TERM={term}  COLORTERM={colorterm}  NO_COLOR={no_color}")
    return _EXIT_OK


# ---------------------------------------------------------------------------
# Argument parser
# ---------------------------------------------------------------------------


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="nerdicons",
        description="Search, browse, and copy Nerd Fonts glyphs.",
    )
    parser.add_argument("--version", "-V", action="version", version=f"nerdicons {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)

    # search -------------------------------------------------------------------
    search_cmd = commands.add_parser("search", help="fuzzy-search icons")
    search_cmd.add_argument("query", help="search query")
    search_cmd.add_argument("--limit", "-n", type=int, default=10, help="max results (default: 10)")
    search_cmd.add_argument(
        "--interactive", "-i", action="store_true", help="open the interactive terminal browser"
    )
    search_cmd.add_argument("--json", "-j", action="store_true", help="output as JSON")
    search_cmd.add_argument(
        "--format",
        "-f",
        metavar="FMT",
        help=(
            "custom format — placeholders: "
            "{glyph} {name} {namespace} {codepoint} {unicode} {icon_set} {ref}"
        ),
    )

    # get ----------------------------------------------------------------------
    get_cmd = commands.add_parser("get", help="exact lookup by name, glyph, or codepoint")
    get_cmd.add_argument("query", help="canonical name, glyph character, or codepoint")
    get_cmd.add_argument("--json", "-j", action="store_true", help="output as JSON")
    get_cmd.add_argument(
        "--format",
        "-f",
        metavar="FMT",
        help="custom format (same placeholders as search)",
    )

    # browse -------------------------------------------------------------------
    browse_cmd = commands.add_parser("browse", help="browse icons interactively")
    browse_cmd.add_argument("query", nargs="?", default="", help="initial search query")

    # copy ---------------------------------------------------------------------
    copy_cmd = commands.add_parser("copy", help="copy the best-matching glyph to clipboard")
    copy_cmd.add_argument("query", help="search query")

    # stats --------------------------------------------------------------------
    commands.add_parser("stats", help="show icon counts per namespace")

    # doctor -------------------------------------------------------------------
    commands.add_parser("doctor", help="diagnose terminal setup and show local metadata")

    return parser


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

_Args = Any  # argparse.Namespace is not generically typed
_Handler = Callable[[_Args], int]

_COMMAND_DISPATCH: dict[str, _Handler] = {
    "search": lambda args: (
        _run_tui(args.query, _search_wrapper) if args.interactive else _cmd_search(args)
    ),
    "get": _cmd_get,
    "browse": _cmd_browse,
    "copy": _cmd_copy,
    "stats": _cmd_stats,
    "doctor": _cmd_doctor,
}


def main(argv: list[str] | None = None) -> int:
    """CLI entry point.  Returns a POSIX exit code."""
    parser = _build_parser()
    args = parser.parse_args(argv)
    handler = _COMMAND_DISPATCH.get(args.command)
    if handler is None:
        parser.print_help()
        return _EXIT_ERR
    return int(handler(args))


if __name__ == "__main__":
    raise SystemExit(main())
