"""Tests for the generator modules (parser + codegen)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from generator.parser import Glyph, parse, sanitize

# ---------------------------------------------------------------------------
# sanitize
# ---------------------------------------------------------------------------


class TestSanitize:
    def test_simple_name(self) -> None:
        assert sanitize("github") == "github"

    def test_hyphens_to_underscores(self) -> None:
        assert sanitize("arrow-left") == "arrow_left"

    def test_leading_digit(self) -> None:
        assert sanitize("3d_rotation") == "icon_3d_rotation"

    def test_keyword(self) -> None:
        assert sanitize("class") == "class_"
        assert sanitize("import") == "import_"

    def test_special_chars(self) -> None:
        assert sanitize("icon.name!@#") == "icon_name"

    def test_empty_fallback(self) -> None:
        assert sanitize("!!!") == "icon"

    def test_collapsed_underscores(self) -> None:
        assert sanitize("a---b___c") == "a_b_c"


# ---------------------------------------------------------------------------
# parse
# ---------------------------------------------------------------------------


class TestParse:
    def test_parse_produces_glyphs(self) -> None:
        source = Path("assets/glyphnames.json")
        if not source.exists():
            pytest.skip("glyphnames.json not available")  # pyright: ignore[reportUnknownMemberType]

        metadata, glyphs = parse(source)
        assert "version" in metadata
        assert len(glyphs) > 0
        assert all(isinstance(g, Glyph) for g in glyphs)

    def test_parse_minimal_input(self, tmp_path: Path) -> None:
        data = {
            "METADATA": {"version": "test", "date": "2026-01-01"},
            "fa-github": {"char": "\uf09b", "code": "F09B"},
            "dev-python": {"char": "\ue73c", "code": "E73C"},
        }
        source = tmp_path / "test.json"
        source.write_text(json.dumps(data), encoding="utf-8")

        metadata, glyphs = parse(source)
        assert metadata["version"] == "test"
        assert len(glyphs) == 2
        namespaces = {g.namespace for g in glyphs}
        assert namespaces == {"fa", "dev"}


# ---------------------------------------------------------------------------
# codegen (integration)
# ---------------------------------------------------------------------------


class TestCodegen:
    def test_emit_produces_files(self, tmp_path: Path) -> None:
        from generator.codegen import emit_docs, emit_package

        data = {
            "METADATA": {"version": "test", "date": "2026-01-01"},
            "fa-github": {"char": "\uf09b", "code": "F09B"},
        }
        source = tmp_path / "test.json"
        source.write_text(json.dumps(data), encoding="utf-8")

        metadata, glyphs = parse(source)
        pkg_dir = tmp_path / "pkg"
        manifest = emit_package(pkg_dir, metadata, glyphs, "deadbeef")

        assert (pkg_dir / "fa.py").exists()
        assert (pkg_dir / "icons.py").exists()
        assert (pkg_dir / "manifest.json").exists()
        assert manifest["total_icon_count"] == 1

        docs_dir = tmp_path / "docs"
        emit_docs(docs_dir, glyphs, manifest)
        assert (docs_dir / "index.md").exists()
        assert (docs_dir / "fa.md").exists()
