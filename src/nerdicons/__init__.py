"""Typed access to every Nerd Fonts glyph.

Quick start::

    from nerdicons import icons

    print(icons.fa.github)  # attribute access
    print(icons.get("fa-github"))  # exact lookup
    print(icons.search("rust"))  # fuzzy search

See :class:`IconRegistry` for the full lookup / search / iteration API.
"""

from __future__ import annotations

from importlib.metadata import PackageNotFoundError, version

from .core import Icon, IconNotFoundError, IconRegistry
from .icons import icons

try:
    __version__: str = version("nerdicons")
except PackageNotFoundError:  # pragma: no cover — editable / dev install
    __version__ = "0.0.0-dev"

__all__ = [
    "Icon",
    "IconNotFoundError",
    "IconRegistry",
    "__version__",
    "icons",
]
