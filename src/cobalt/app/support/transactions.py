"""Transaction helpers shared by services.

This module implements the transaction helpers shared by services.
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import TYPE_CHECKING

from sqlalchemy.exc import IntegrityError

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator, Callable

    from cobalt.app.exceptions.application_error import ApplicationError


@asynccontextmanager
async def translating_integrity_errors(
    error: Callable[[], ApplicationError],
) -> AsyncGenerator[None, None]:
    """Translate ``IntegrityError`` in the block using ``error``.

    Lets a caller map a lost uniqueness race to its domain error (for
    example a duplicate email) without repeating try/except plumbing:

    ```python
    async with translating_integrity_errors(
        lambda: EmailAlreadyRegisteredError(user.email),
    ):
        await repository.save(user)
    ```
    """
    try:
        yield
    except IntegrityError as exc:
        raise error() from exc
