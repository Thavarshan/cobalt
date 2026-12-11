"""Base application exception.

This module implements the base application exception.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar

if TYPE_CHECKING:
    from collections.abc import Mapping


class ApplicationError(Exception):
    """Base class for expected application errors.

    Subclasses describe how the error should be rendered and logged, so the
    central handler does not need a mapping for every individual error.
    """

    status_code: ClassVar[int] = 500
    code: ClassVar[str] = "application_error"
    headers: ClassVar[Mapping[str, str] | None] = None

    def __init__(self, message: str = "An application error occurred.") -> None:
        """Build an application error with ``message``.

        Args:
            message: Message text.
        """
        super().__init__(message)
        self.errors: Mapping[str, list[str]] | None = None
