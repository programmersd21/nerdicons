# Examples

These examples use only the public API and can be run from the repository root after installing the project:

```bash
python -m pip install -e .
python examples/basic.py
python examples/lookup.py
```

For an interactive terminal browser:

```bash
nerdicons browse
nerdicons search python --interactive
```

The browser is centered and keeps the terminal background unchanged. It runs on Unix-like terminals and Windows
terminals with ANSI output. The header shows the match count, the footer lists the core controls, and terminals with
mouse input support single-click selection, double-click copy, and wheel scrolling.

The glyphs are Unicode characters from Nerd Fonts. If your terminal shows a square, select a Nerd Font in the
terminal profile; the Python values and lookups still work independently of rendering.
