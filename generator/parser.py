"""Parse the canonical Nerd Fonts glyph metadata.

Reads the upstream ``glyphnames.json`` snapshot and produces a flat list of
:class:`Glyph` records with stable, collision-free Python identifiers.
"""

from __future__ import annotations

import json
import keyword
import logging
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final

log: Final = logging.getLogger(__name__)

ICON_SET_NAMES: Final[dict[str, str]] = {
    "cod": "Codicons",
    "custom": "Custom",
    "dev": "Devicons",
    "extra": "Extra Symbols",
    "fa": "Font Awesome",
    "fae": "Font Awesome Extension",
    "iec": "IEC Power Symbols",
    "indent": "Indentation",
    "indentation": "Indentation",
    "linux": "Font Linux",
    "md": "Material Design Icons",
    "oct": "Octicons",
    "pl": "Powerline",
    "ple": "Powerline Extra",
    "pom": "Pomodoro",
    "seti": "Seti UI",
    "weather": "Weather Icons",
}


@dataclass(frozen=True, slots=True)
class Glyph:
    """One parsed glyph from the upstream metadata."""

    canonical_name: str
    namespace: str
    name: str
    identifier: str
    glyph: str
    codepoint: str
    icon_set: str


def sanitize(name: str) -> str:
    """Convert an upstream name to a valid, stable Python identifier.

    Rules:
      - Replace non-alphanumeric characters with underscores.
      - Collapse consecutive underscores and strip leading/trailing ones.
      - Prefix with ``icon_`` if the result starts with a digit.
      - Append ``_`` if the result is a Python keyword.
    """
    result = re.sub(r"[^0-9a-zA-Z_]", "_", name.lower())
    result = re.sub(r"_+", "_", result).strip("_") or "icon"
    if result[0].isdigit():
        result = f"icon_{result}"
    if keyword.iskeyword(result):
        result = f"{result}_"
    return result


def parse(path: Path) -> tuple[dict[str, Any], list[Glyph]]:
    """Parse *path* and return ``(metadata, glyphs)``.

    The metadata dict comes from the ``"METADATA"`` key in the JSON file.
    Glyphs are sorted by ``(namespace, identifier)`` with stable collision
    suffixes (``_2``, ``_3``, …).
    """
    log.info("Parsing %s", path)
    raw = json.loads(path.read_text(encoding="utf-8"))
    metadata = raw.pop("METADATA")

    grouped: dict[str, list[tuple[str, dict[str, str]]]] = {}
    for canonical_name, entry in raw.items():
        namespace, name = canonical_name.split("-", 1)
        grouped.setdefault(namespace, []).append((name, entry))

    glyphs: list[Glyph] = []
    for namespace, entries in sorted(grouped.items()):
        candidates: dict[str, list[tuple[str, dict[str, str]]]] = {}
        for name, entry in entries:
            candidates.setdefault(sanitize(name), []).append((name, entry))

        for identifier, collisions in sorted(candidates.items()):
            # Stable collision rule: order by original upstream name, then
            # codepoint; the first keeps the base identifier, following
            # entries get _2, _3, ….
            for index, (name, entry) in enumerate(
                sorted(collisions, key=lambda item: (item[0], item[1]["code"])), 1
            ):
                suffix = "" if index == 1 else f"_{index}"
                glyphs.append(
                    Glyph(
                        canonical_name=f"{namespace}-{name}",
                        namespace=namespace,
                        name=name,
                        identifier=identifier + suffix,
                        glyph=entry["char"],
                        codepoint=entry["code"].lower(),
                        icon_set=ICON_SET_NAMES.get(namespace, namespace.title()),
                    )
                )
            if len(collisions) > 1:
                log.debug(
                    "Resolved %d collisions for %s.%s",
                    len(collisions),
                    namespace,
                    identifier,
                )

    log.info("Parsed %d glyphs across %d namespaces", len(glyphs), len(grouped))
    return metadata, glyphs
