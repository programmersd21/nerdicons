"""Tests for the nerdicons CLI."""

from __future__ import annotations

import json
import subprocess
import sys
from typing import Any, cast


def _run(*args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    """Run ``nerdicons`` with *args* and return the completed process."""
    return subprocess.run(
        [sys.executable, "-m", "nerdicons.cli", *args],
        capture_output=True,
        text=True,
        check=check,
    )


# ---------------------------------------------------------------------------
# search
# ---------------------------------------------------------------------------


class TestSearch:
    def test_basic_search(self) -> None:
        result = _run("search", "github")
        assert result.returncode == 0
        assert "github" in result.stdout.lower()

    def test_search_limit(self) -> None:
        result = _run("search", "arrow", "--limit", "3")
        lines = result.stdout.strip().splitlines()
        assert len(lines) <= 3

    def test_search_json(self) -> None:
        result = _run("search", "rust", "--json")
        data = cast(list[dict[str, Any]], json.loads(result.stdout))
        assert isinstance(data, list)
        assert len(data) > 0
        assert "name" in data[0]
        assert "glyph" in data[0]

    def test_search_format(self) -> None:
        result = _run("search", "github", "--format", "{glyph}:{codepoint}")
        assert ":" in result.stdout.strip().splitlines()[0]


# ---------------------------------------------------------------------------
# get
# ---------------------------------------------------------------------------


class TestGet:
    def test_get_by_name(self) -> None:
        result = _run("get", "fa-github")
        assert result.returncode == 0
        assert "github" in result.stdout.lower()

    def test_get_json(self) -> None:
        result = _run("get", "fa-github", "--json")
        data = json.loads(result.stdout)
        assert data["name"] == "github"
        assert data["namespace"] == "fa"

    def test_get_not_found(self) -> None:
        result = _run("get", "definitely-not-an-icon", check=False)
        assert result.returncode != 0


# ---------------------------------------------------------------------------
# stats
# ---------------------------------------------------------------------------


class TestStats:
    def test_stats(self) -> None:
        result = _run("stats")
        assert result.returncode == 0
        assert "Nerd Fonts" in result.stdout
        assert "icons" in result.stdout.lower()


# ---------------------------------------------------------------------------
# doctor
# ---------------------------------------------------------------------------


class TestDoctor:
    def test_doctor(self) -> None:
        result = _run("doctor")
        assert result.returncode == 0
        assert "nerdicons" in result.stdout.lower()
        assert "Nerd Fonts" in result.stdout


# ---------------------------------------------------------------------------
# version
# ---------------------------------------------------------------------------


class TestVersion:
    def test_version_flag(self) -> None:
        result = _run("--version", check=False)
        assert "nerdicons" in result.stdout.lower() or "nerdicons" in result.stderr.lower()
