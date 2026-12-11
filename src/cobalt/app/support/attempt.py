"""Attempt an awaitable and return expected failures as data.

This module implements the attempt an awaitable and return expected failures as
data.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Awaitable


@dataclass(frozen=True, slots=True)
class Ok[T]:
    """A successful result.

    Attributes:
        value: Value to process.
    """

    value: T


@dataclass(frozen=True, slots=True)
class Err[E: Exception]:
    """A failed result.

    Attributes:
        error: Error factory or exception instance.
    """

    error: E


type Result[T, E: Exception] = Ok[T] | Err[E]


async def attempt[T, E: Exception](
    awaitable: Awaitable[T],
    *,
    catch: type[E] | tuple[type[E], ...],
) -> Result[T, E]:
    """Await a value and return expected failures as data.

    Exceptions that do not match ``catch`` propagate to the caller.
    Task cancellation also propagates, unless you explicitly widen
    the type constraints to include it.
    """
    try:
        return Ok(await awaitable)
    except catch as error:
        return Err(error)
