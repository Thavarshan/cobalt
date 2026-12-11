"""Lookup helpers shared by services and controllers.

This module implements the lookup helpers shared by services and controllers.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Callable

    from cobalt.app.exceptions.application_error import ApplicationError


def require_found[T](
    record: T | None,
    error: Callable[[], ApplicationError],
) -> T:
    """Return ``record`` or raise the error produced by ``error``.

    Args:
        record: Record to persist or inspect.
        error: Error factory or exception instance.

    Returns:
        ``record`` or raise the error produced by ``error``.
    """
    if record is None:
        raise error()
    return record
