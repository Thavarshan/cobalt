"""Path matching shared by code that configures path prefixes.

This module implements the path matching shared by code that configures path
prefixes.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterable


def matches_path(path: str, prefixes: Iterable[str]) -> bool:
    """Return whether ``path`` equals or lives below a configured prefix.

    Args:
        path: Path to resolve.
        prefixes: Iterable supplied by the caller.

    Returns:
        Whether ``path`` equals or lives below a configured prefix.
    """
    return any(
        path == prefix or path.startswith(prefix.rstrip("/") + "/")
        for prefix in prefixes
    )
