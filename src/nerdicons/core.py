"""Small runtime primitives for generated Nerd Fonts icons."""

from __future__ import annotations

import importlib
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass
from typing import Any, Final

try:
    _rapidfuzz = importlib.import_module("rapidfuzz")

    fuzz: Any = _rapidfuzz.fuzz
    process: Any = _rapidfuzz.process
except ImportError:  # pragma: no cover - dependency is installed in packaged use
    from difflib import SequenceMatcher

    class _FallbackFuzz:
        @staticmethod
        def WRatio(query: str, choice: str) -> float:
            return SequenceMatcher(None, query, choice).ratio() * 100

    class _FallbackProcess:
        @staticmethod
        def extract(
            query: str, choices: tuple[str, ...], *, scorer: Callable[[str, str], float], limit: int
        ) -> list[tuple[str, float, int]]:
            return sorted(
                ((choice, scorer(query, choice), index) for index, choice in enumerate(choices)),
                key=lambda item: -item[1],
            )[:limit]

    fuzz, process = _FallbackFuzz(), _FallbackProcess()


class IconNotFoundError(LookupError):
    """Raised when no icon has the requested canonical name or codepoint."""


_NAMESPACE_PRIORITY: Final[dict[str, int]] = {
    "fa": 0,
    "dev": 1,
    "md": 2,
    "cod": 3,
    "seti": 4,
    "fae": 5,
}


@dataclass(frozen=True, slots=True)
class Icon:
    """One Nerd Fonts glyph.

    Attributes:
        name: Original upstream glyph name.
        glyph: The rendered Unicode character.
        codepoint: Hexadecimal codepoint string (lowercase, no ``U+`` prefix).
        icon_set: Human-readable icon set name (e.g. ``"Font Awesome"``).
        namespace: Short namespace key (e.g. ``"fa"``, ``"md"``).
    """

    name: str
    glyph: str
    codepoint: str
    icon_set: str
    namespace: str

    def __str__(self) -> str:
        return self.glyph

    def __repr__(self) -> str:
        return f"Icon({self.namespace}-{self.name!r}, U+{self.codepoint.upper()}, {self.glyph!r})"

    def unicode(self) -> str:
        """Return the codepoint in standard ``U+XXXX`` notation."""
        return f"U+{self.codepoint.upper()}"


class IconRegistry:
    """Read-only, indexable collection of :class:`Icon` instances.

    Supports lookup by canonical name (``namespace-name``), raw glyph character,
    or hexadecimal codepoint.  Iteration, membership testing, and subscript
    access are all provided so the registry behaves like a read-only mapping.
    """

    __slots__ = ("_by_codepoint", "_by_glyph", "_by_name", "_icons", "_namespace_names")

    def __init__(self, icons: Iterable[Icon]) -> None:
        self._icons: tuple[Icon, ...] = tuple(icons)
        self._by_name: dict[str, Icon] = {
            f"{icon.namespace}-{icon.name}": icon for icon in self._icons
        }
        self._by_codepoint: dict[str, Icon] = {icon.codepoint.lower(): icon for icon in self._icons}
        self._by_glyph: dict[str, Icon] = {icon.glyph: icon for icon in self._icons}
        self._namespace_names: tuple[str, ...] = tuple(
            sorted({icon.namespace for icon in self._icons})
        )

    # -- Lookup ----------------------------------------------------------------

    def get(self, query: str) -> Icon:
        """Return an icon by canonical ``namespace-name``, glyph, or codepoint.

        Raises :class:`IconNotFoundError` when nothing matches.
        """
        normalized = query.removeprefix("U+").removeprefix("u+").lower()
        icon = (
            self._by_name.get(query)
            or self._by_glyph.get(query)
            or self._by_codepoint.get(normalized)
        )
        if icon is None:
            raise IconNotFoundError(f"No Nerd Fonts icon matches {query!r}")
        return icon

    def from_codepoint(self, codepoint: str) -> Icon:
        """Return an icon by hexadecimal codepoint, with or without ``U+``."""
        return self.get(codepoint)

    # -- Search ----------------------------------------------------------------

    def search(self, query: str, *, limit: int = 10) -> list[Icon]:
        """Return fuzzy-ranked icons, preferring canonical-name substring matches.

        Results are scored by rapidfuzz (or stdlib fallback) and then re-ranked
        to prioritize exact name hits, substring containment, and well-known
        namespaces.
        """
        if limit < 1:
            return []
        query_lower = query.lower()
        names = tuple(self._by_name)
        matches = process.extract(
            query_lower, names, scorer=fuzz.WRatio, limit=max(limit * 4, limit)
        )
        ranked = sorted(
            ((name, score) for name, score, _ in matches),
            key=lambda item: (
                # Exact name match (after namespace prefix) wins.
                item[0].split("-", 1)[1].lower() != query_lower
                if "-" in item[0]
                else item[0].lower() != query_lower,
                # Substring containment.
                query_lower not in item[0].lower(),
                # Prefer well-known namespaces.
                _NAMESPACE_PRIORITY.get(item[0].split("-", 1)[0], 99),
                # Higher fuzzy score first.
                -item[1],
                # Shorter names first (more specific).
                len(item[0]),
                # Alphabetical tiebreaker.
                item[0],
            ),
        )
        return [self._by_name[name] for name, _ in ranked[:limit]]

    # -- Introspection ---------------------------------------------------------

    def namespaces(self) -> tuple[str, ...]:
        """Return a sorted tuple of available namespace keys."""
        return self._namespace_names

    # -- Container protocol ----------------------------------------------------

    def __len__(self) -> int:
        return len(self._icons)

    def __iter__(self) -> Iterator[Icon]:
        return iter(self._icons)

    def __contains__(self, query: object) -> bool:
        """Test membership by canonical name, glyph, or codepoint."""
        if not isinstance(query, str):
            return False
        try:
            self.get(query)
        except IconNotFoundError:
            return False
        return True

    def __getitem__(self, query: str) -> Icon:
        """Subscript access — delegates to :meth:`get`."""
        return self.get(query)
