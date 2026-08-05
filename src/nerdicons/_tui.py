"""Interactive terminal browser for nerdicons.

Provides a dependency-free TUI using ``curses`` on Unix-like systems and raw
ANSI escape sequences on Windows.  The browser is centered in the terminal,
supports keyboard navigation (j/k, arrows), mouse interaction (click, scroll),
and copies the selected glyph to the clipboard on Enter.
"""

from __future__ import annotations

import contextlib
import os
import shutil
import subprocess
import sys
from collections.abc import Callable, Iterable
from typing import Any

from .core import Icon


def copy_to_clipboard(value: str) -> bool:
    """Copy *value* to the system clipboard.  Return ``True`` on success."""
    for command in (("wl-copy",), ("pbcopy",), ("xclip", "-selection", "clipboard")):
        if shutil.which(command[0]):
            subprocess.run(command, input=value, text=True, check=True)
            return True
    return False


def _fit(text: str, width: int) -> str:
    """Truncate *text* to *width* with an ellipsis when needed."""
    if width <= 0:
        return ""
    return text if len(text) <= width else text[: max(0, width - 1)] + "…"


def _supports_mouse() -> bool:
    return os.name != "nt"


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------


def run(initial_query: str, search_fn: Callable[[str], Iterable[Icon]]) -> int:
    """Launch the interactive browser.  Returns an exit code."""
    if os.name == "nt":
        return _run_windows(initial_query, search_fn)
    return _run_curses(initial_query, search_fn)


# ---------------------------------------------------------------------------
# Unix / curses implementation
# ---------------------------------------------------------------------------


def _run_curses(initial_query: str, search_fn: Callable[[str], Iterable[Icon]]) -> int:
    import curses

    query = initial_query

    def _screen(window: Any) -> None:
        nonlocal query
        with contextlib.suppress(curses.error):
            curses.curs_set(0)
        with contextlib.suppress(curses.error):
            curses.use_default_colors()
        if _supports_mouse():
            with contextlib.suppress(curses.error):
                curses.mousemask(curses.ALL_MOUSE_EVENTS | curses.REPORT_MOUSE_POSITION)

        if curses.has_colors():
            curses.start_color()
            curses.init_pair(1, curses.COLOR_CYAN, -1)
            curses.init_pair(2, curses.COLOR_WHITE, -1)
            curses.init_pair(3, curses.COLOR_BLACK, curses.COLOR_CYAN)

        def pair(number: int) -> int:
            return curses.color_pair(number) if curses.has_colors() else 0

        selected = 0
        while True:
            matches: list[Icon] = list(search_fn(query))
            selected = min(selected, max(0, len(matches) - 1))
            window.erase()
            height, width = window.getmaxyx()

            if height < 12 or width < 44:
                window.addnstr(0, 0, "terminal too small for nerdicons browse", max(0, width - 1))
                window.addnstr(1, 0, "resize to at least 44x12", max(0, width - 1), curses.A_DIM)
                window.refresh()
                key = window.get_wch()
                if key in ("\x1b", "q"):
                    return
                continue

            panel_height = min(max(12, len(matches) + 8), height - 4)
            panel_width = min(100, max(52, width - 10))
            top = max(2, (height - panel_height) // 2)
            left = max(5, (width - panel_width) // 2)
            panel = window.subwin(panel_height, panel_width, top, left)
            panel.erase()
            if curses.has_colors():
                panel.bkgd(" ", pair(2))
            panel.border()

            header_x = 2
            inner_width = panel_width - 4
            title = "nerdicons"
            subtitle = "terminal icon browser"
            help_text = "Enter copy  Esc quit  j/k or ↑↓ move"
            match_count = len(matches)
            count_text = f"{match_count} match" if match_count == 1 else f"{match_count} matches"

            panel.addnstr(0, header_x, f" {title} ", max(0, inner_width), pair(1) | curses.A_BOLD)
            panel.addnstr(0, panel_width - len(subtitle) - 3, subtitle, len(subtitle), curses.A_DIM)
            panel.addnstr(1, header_x, "Search", 6, curses.A_DIM)
            prompt = f"> {query}" if query else "> type to search"
            panel.addnstr(
                1,
                header_x + 8,
                _fit(prompt, panel_width - header_x - 10),
                panel_width - header_x - 10,
                curses.A_BOLD,
            )
            panel.addnstr(
                1, panel_width - len(count_text) - 3, count_text, len(count_text), curses.A_DIM
            )
            panel.addnstr(2, 1, "─" * max(1, panel_width - 2), panel_width - 2, curses.A_DIM)

            # -- result list ---------------------------------------------------
            list_top = 3
            list_bottom = panel_height - 3
            visible_rows = max(0, list_bottom - list_top)
            scroll = 0
            if selected >= visible_rows and visible_rows > 0:
                scroll = selected - visible_rows + 1
            scroll = min(scroll, max(0, len(matches) - visible_rows))
            visible_matches = matches[scroll : scroll + visible_rows]

            for row_offset, icon in enumerate(visible_matches):
                row = list_top + row_offset
                highlighted = scroll + row_offset == selected
                marker = "▸" if highlighted else " "
                left_col = f"{marker} {icon.glyph}  {icon.namespace}-{icon.name}"
                right_col = icon.unicode()
                left_width = max(0, panel_width - len(right_col) - 7)
                attrs = (
                    pair(3) | curses.A_BOLD
                    if highlighted and curses.has_colors()
                    else curses.A_REVERSE
                )
                if highlighted:
                    panel.addnstr(row, 1, _fit(left_col, left_width), left_width, attrs)
                    panel.addnstr(
                        row, panel_width - len(right_col) - 3, right_col, len(right_col), attrs
                    )
                else:
                    panel.addnstr(row, 1, _fit(left_col, left_width), left_width, 0)
                    panel.addnstr(
                        row,
                        panel_width - len(right_col) - 3,
                        right_col,
                        len(right_col),
                        curses.A_DIM,
                    )

            # -- footer --------------------------------------------------------
            detail_y = panel_height - 2
            if matches:
                icon = matches[selected]
                detail = f"{icon.namespace}.{icon.name}  {icon.codepoint}  {icon.icon_set}"
            else:
                detail = "No results"
            panel.addnstr(detail_y, 2, _fit(detail, panel_width - 4), panel_width - 4, curses.A_DIM)
            panel.addnstr(
                panel_height - 1,
                max(2, panel_width - len(help_text) - 3),
                help_text,
                len(help_text),
                curses.A_DIM,
            )
            panel.refresh()

            # -- input ---------------------------------------------------------
            key = window.get_wch()
            if key in ("\x1b", "q"):
                return
            if key in (curses.KEY_MOUSE,):
                try:
                    _, mx, my, _, button = curses.getmouse()
                except curses.error:
                    continue
                in_panel = top <= my < top + panel_height and left <= mx < left + panel_width
                if not in_panel or not matches:
                    continue
                if button in (curses.BUTTON4_PRESSED, curses.BUTTON5_PRESSED):
                    delta = -1 if button == curses.BUTTON4_PRESSED else 1
                    selected = min(max(0, len(matches) - 1), max(0, selected + delta))
                    continue
                row = my - top
                if list_top <= row < list_bottom:
                    candidate = scroll + (row - list_top)
                    if candidate < len(matches):
                        selected = candidate
                        if button == curses.BUTTON1_DOUBLE_CLICKED and copy_to_clipboard(
                            matches[selected].glyph
                        ):
                            return
                continue
            if key in (curses.KEY_UP, "k"):
                selected = max(0, selected - 1)
            elif key in (curses.KEY_DOWN, "j"):
                selected = min(max(0, len(matches) - 1), selected + 1)
            elif key in (curses.KEY_BACKSPACE, "\b", "\x7f"):
                query = query[:-1]
            elif key in ("\n", "\r") and matches:
                icon = matches[selected]
                if copy_to_clipboard(icon.glyph):
                    return
            elif isinstance(key, str) and key.isprintable():
                query += key

    curses.wrapper(_screen)
    return 0


# ---------------------------------------------------------------------------
# Windows / VT100 implementation
# ---------------------------------------------------------------------------


def _run_windows(initial_query: str, search_fn: Callable[[str], Iterable[Icon]]) -> int:
    ctypes_module = __import__("ctypes")
    msvcrt_module = __import__("msvcrt")

    query = initial_query
    selected = 0

    kernel32 = ctypes_module.windll.kernel32
    stdout = kernel32.GetStdHandle(-11)
    mode = ctypes_module.c_uint()
    kernel32.GetConsoleMode(stdout, ctypes_module.byref(mode))
    kernel32.SetConsoleMode(stdout, mode.value | 0x0004)

    def clear_screen() -> None:
        sys.stdout.write("\x1b[2J\x1b[H")

    def hide_cursor() -> None:
        sys.stdout.write("\x1b[?25l")

    def show_cursor() -> None:
        sys.stdout.write("\x1b[?25h")

    def size() -> tuple[int, int]:
        return shutil.get_terminal_size(fallback=(80, 24))

    try:
        hide_cursor()
        while True:
            matches: list[Icon] = list(search_fn(query))
            selected = min(selected, max(0, len(matches) - 1))
            columns, rows = size()
            clear_screen()

            if rows < 12 or columns < 44:
                print("terminal too small for nerdicons browse")
                print("resize to at least 44x12")
                if msvcrt_module.getwch() in ("\x1b", "q"):
                    return 0
                continue

            panel_height = min(max(12, len(matches) + 8), rows - 4)
            panel_width = min(100, max(52, columns - 10))
            top = max(1, (rows - panel_height) // 2)
            left_pad = max(2, (columns - panel_width) // 2)
            content_width = panel_width - 4

            # Capture loop-locals explicitly to avoid B023 closure-over-loop-var.
            def line(text: str = "", _lp: int = left_pad, _cw: int = content_width) -> str:
                return f"{' ' * _lp}\u2502 {_fit(text, _cw).ljust(_cw)} \u2502"

            top_border = f"{' ' * left_pad}┌{'─' * (panel_width - 2)}┐"
            bottom_border = f"{' ' * left_pad}└{'─' * (panel_width - 2)}┘"
            empty = f"{' ' * left_pad}│{' ' * (panel_width - 2)}│"
            block = [empty] * panel_height
            block[0] = top_border
            block[-1] = bottom_border
            block[1] = line(" nerdicons")
            block[2] = line(" terminal icon browser")
            count_text = f"{len(matches)} match" if len(matches) == 1 else f"{len(matches)} matches"
            query_text = query if query else "type to search"
            block[3] = line(f" Search  > {query_text}")
            block[4] = line(f" {count_text}")

            list_top = 5
            list_bottom = panel_height - 3
            visible_rows = max(0, list_bottom - list_top)
            scroll = 0
            if selected >= visible_rows and visible_rows > 0:
                scroll = selected - visible_rows + 1
            scroll = min(scroll, max(0, len(matches) - visible_rows))

            for row_offset, icon in enumerate(matches[scroll : scroll + visible_rows]):
                highlighted = scroll + row_offset == selected
                marker = "▸" if highlighted else " "
                left_col = f"{marker} {icon.glyph}  {icon.namespace}-{icon.name}"
                right_col = icon.unicode()
                left_width = max(0, content_width - len(right_col) - 2)
                text = f"{_fit(left_col, left_width).ljust(left_width)}  {right_col}"
                block[list_top + row_offset] = line(text)

            if matches:
                icon = matches[selected]
                detail = f"{icon.namespace}.{icon.name}  {icon.codepoint}  {icon.icon_set}"
            else:
                detail = "No results"
            block[-3] = line(detail)
            block[-2] = line(" Enter copy  Esc quit  j/k or arrows move")

            for _ in range(top):
                print()
            for row in block:
                print(row)
            sys.stdout.flush()

            key = msvcrt_module.getwch()
            if key in ("\x1b", "q"):
                return 0
            if key in ("\r", "\n") and matches:
                icon = matches[selected]
                if copy_to_clipboard(icon.glyph):
                    return 0
            elif key in ("\b", "\x7f"):
                query = query[:-1]
            elif key in ("H", "P", "K", "M"):
                if key == "H":
                    selected = max(0, selected - 1)
                elif key == "P":
                    selected = min(max(0, len(matches) - 1), selected + 1)
            elif key in ("k", "K"):
                selected = max(0, selected - 1)
            elif key in ("j", "J"):
                selected = min(max(0, len(matches) - 1), selected + 1)
            elif key == "\x00" or key == "\xe0":
                arrow = msvcrt_module.getwch()
                if arrow == "H":
                    selected = max(0, selected - 1)
                elif arrow == "P":
                    selected = min(max(0, len(matches) - 1), selected + 1)
            elif key.isprintable():
                query += key
    finally:
        show_cursor()

    return 0  # unreachable, but keeps type checkers happy
