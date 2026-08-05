"""Shared fixtures for nerdicons tests."""

from __future__ import annotations

import pytest

from nerdicons import icons
from nerdicons.core import Icon


@pytest.fixture()  # type: ignore[untyped-decorator]
def github_icon() -> Icon:
    """The well-known ``fa-github`` icon for use in assertions."""
    result = icons.fa.github
    assert isinstance(result, Icon)
    return result
