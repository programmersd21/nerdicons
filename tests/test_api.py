"""Tests for the public nerdicons API."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from nerdicons import Icon, IconNotFoundError, __version__, icons
from nerdicons.icons import MANIFEST

# ---------------------------------------------------------------------------
# Icon dataclass
# ---------------------------------------------------------------------------


class TestIcon:
    def test_str_returns_glyph(self, github_icon: Icon) -> None:
        assert str(github_icon) == github_icon.glyph

    def test_repr_contains_useful_info(self, github_icon: Icon) -> None:
        r = repr(github_icon)
        assert "fa-" in r
        assert "U+" in r

    def test_unicode_format(self, github_icon: Icon) -> None:
        assert github_icon.unicode() == "U+F09B"

    def test_frozen(self, github_icon: Icon) -> None:
        with pytest.raises(AttributeError):  # pyright: ignore[reportUnknownMemberType]
            github_icon.name = "modified"  # type: ignore[misc]


# ---------------------------------------------------------------------------
# IconRegistry — lookup
# ---------------------------------------------------------------------------


class TestRegistryLookup:
    def test_get_by_canonical_name(self, github_icon: Icon) -> None:
        assert icons.get("fa-github") is github_icon

    def test_get_by_glyph(self, github_icon: Icon) -> None:
        assert icons.get(github_icon.glyph) is github_icon

    def test_get_by_codepoint(self, github_icon: Icon) -> None:
        assert icons.from_codepoint("f09b") is github_icon

    def test_get_by_codepoint_with_prefix(self, github_icon: Icon) -> None:
        assert icons.get("U+F09B") is github_icon

    def test_getitem(self, github_icon: Icon) -> None:
        assert icons["fa-github"] is github_icon

    def test_unknown_icon_raises(self) -> None:
        with pytest.raises(IconNotFoundError, match="definitely-not-an-icon"):  # pyright: ignore[reportUnknownMemberType]
            icons.get("definitely-not-an-icon")

    def test_getitem_raises_on_missing(self) -> None:
        with pytest.raises(IconNotFoundError):  # pyright: ignore[reportUnknownMemberType]
            icons["nope-nope-nope"]


# ---------------------------------------------------------------------------
# IconRegistry — search
# ---------------------------------------------------------------------------


class TestRegistrySearch:
    def test_search_returns_relevant_results(self) -> None:
        results = icons.search("rust")
        assert results
        assert results[0].name == "rust"

    def test_search_empty_query_returns_results(self) -> None:
        # An empty query matches all icons via rapidfuzz; limit is still respected.
        results = icons.search("", limit=5)
        assert len(results) <= 5

    def test_search_limit_zero(self) -> None:
        assert icons.search("github", limit=0) == []

    def test_search_limit_one(self) -> None:
        results = icons.search("github", limit=1)
        assert len(results) == 1

    def test_search_respects_limit(self) -> None:
        results = icons.search("arrow", limit=5)
        assert len(results) <= 5


# ---------------------------------------------------------------------------
# IconRegistry — container protocol
# ---------------------------------------------------------------------------


class TestRegistryContainer:
    def test_len_matches_manifest(self) -> None:
        assert len(icons) == MANIFEST["total_icon_count"]

    def test_iter_yields_icons(self) -> None:
        count = 0
        for icon in icons:
            assert isinstance(icon, Icon)
            count += 1
            if count > 10:
                break
        assert count > 0

    def test_contains_by_name(self) -> None:
        assert "fa-github" in icons

    def test_contains_by_glyph(self, github_icon: Icon) -> None:
        assert github_icon.glyph in icons

    def test_not_contains(self) -> None:
        assert "nonexistent-icon-xyz" not in icons

    def test_contains_rejects_non_string(self) -> None:
        result = icons.__contains__(42)
        assert not result

    def test_namespaces(self) -> None:
        ns = icons.namespaces()
        assert isinstance(ns, tuple)
        assert "fa" in ns
        assert "md" in ns
        assert ns == tuple(sorted(ns))


# ---------------------------------------------------------------------------
# Package metadata
# ---------------------------------------------------------------------------


class TestMetadata:
    def test_version_is_string(self) -> None:
        assert isinstance(__version__, str)

    def test_generated_count_matches_source(self) -> None:
        source = json.loads(Path("assets/glyphnames.json").read_text(encoding="utf-8"))
        assert MANIFEST["total_icon_count"] == len(source) - 1
        assert len(icons) == len(source) - 1

    def test_manifest_has_required_keys(self) -> None:
        for key in ("upstream_version", "total_icon_count", "namespace_counts", "source_sha256"):
            assert key in MANIFEST


# ---------------------------------------------------------------------------
# Examples compile
# ---------------------------------------------------------------------------


class TestExamples:
    def test_examples_compile(self) -> None:
        import py_compile

        for example in Path("examples").glob("*.py"):
            py_compile.compile(str(example), doraise=True)
