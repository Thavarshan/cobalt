"""Small Laravel-style convenience helpers.

This module implements the small Laravel-style convenience helpers.
"""

from __future__ import annotations

import asyncio
from collections.abc import Sized
from functools import cache
from time import sleep
from typing import TYPE_CHECKING, NoReturn

from starlette.exceptions import HTTPException

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable, Iterable, Mapping


def tap[T](value: T, callback: Callable[[T], object] | None = None) -> T:
    """Pass ``value`` to ``callback`` and return it unchanged.

    Args:
        value: Value to process.
        callback: Callback to invoke.

    Returns:
        ``value`` to ``callback`` and return it unchanged.
    """
    if callback is not None:
        callback(value)
    return value


def once[T](function: Callable[..., T]) -> Callable[..., T]:
    """Memoize ``function`` by its arguments.

    The wrapped function must receive hashable arguments so results can be
    cached across calls.
    """
    return cache(function)


def retry[T](
    times: int,
    callback: Callable[[], T],
    *,
    delay: float = 0.0,
    should_retry: Callable[[Exception], bool] | None = None,
) -> T:
    """Call ``callback`` up to ``times`` times, sleeping ``delay`` seconds.

    Args:
        times: Number of attempts.
        callback: Callback to invoke.
        delay: Delay in seconds before the next attempt.
        should_retry: Callable supplied by the caller.

    Returns:
        ``callback`` up to ``times`` times, sleeping ``delay`` seconds.
    """
    _validate_times(times)

    attempt = 0
    while True:
        attempt += 1
        try:
            return callback()
        except Exception as error:
            if not _should_retry(error, attempt, times, should_retry):
                raise
            if delay:
                sleep(delay)


async def retry_async[T](
    times: int,
    callback: Callable[[], Awaitable[T]],
    *,
    delay: float = 0.0,
    should_retry: Callable[[Exception], bool] | None = None,
) -> T:
    """Asynchronous variant of :func:`retry`.

    Args:
        times: Number of attempts.
        callback: Callback to invoke.
        delay: Delay in seconds before the next attempt.
        should_retry: Callable supplied by the caller.

    Returns:
        Variant of :func:`retry`.
    """
    _validate_times(times)

    attempt = 0
    while True:
        attempt += 1
        try:
            return await callback()
        except Exception as error:
            if not _should_retry(error, attempt, times, should_retry):
                raise
            if delay:
                await asyncio.sleep(delay)


def _validate_times(times: int) -> None:
    """Raise when ``times`` is not a positive attempt count."""
    if times < 1:
        message = "Retry attempts must be at least 1."
        raise ValueError(message)


def _should_retry(
    error: Exception,
    attempt: int,
    times: int,
    predicate: Callable[[Exception], bool] | None,
) -> bool:
    """Return whether ``error`` should be retried after ``attempt``."""
    return attempt < times and (predicate is None or predicate(error))


def abort(
    status_code: int,
    message: str = "",
    *,
    headers: Mapping[str, str] | None = None,
) -> NoReturn:
    """Raise an HTTP exception rendered by the central error handler.

    Args:
        status_code: HTTP status code.
        message: Message text.
        headers: HTTP headers mapping.

    Returns:
        An HTTP exception rendered by the central error handler.
    """
    raise HTTPException(
        status_code=status_code,
        detail=message or f"HTTP {status_code}",
        headers=headers,
    )


def abort_if(
    condition: object,
    status_code: int,
    message: str = "",
    *,
    headers: Mapping[str, str] | None = None,
) -> None:
    """Abort with ``status_code`` when ``condition`` is truthy.

    Args:
        condition: Condition.
        status_code: HTTP status code.
        message: Message text.
        headers: HTTP headers mapping.
    """
    if condition:
        abort(status_code, message, headers=headers)


def abort_unless(
    condition: object,
    status_code: int,
    message: str = "",
    *,
    headers: Mapping[str, str] | None = None,
) -> None:
    """Abort with ``status_code`` when ``condition`` is falsy.

    Args:
        condition: Condition.
        status_code: HTTP status code.
        message: Message text.
        headers: HTTP headers mapping.
    """
    if not condition:
        abort(status_code, message, headers=headers)


def blank(value: object) -> bool:
    """Return whether ``value`` is blank by Laravel-style rules.

    Args:
        value: Value to process.

    Returns:
        Whether ``value`` is blank by Laravel-style rules.
    """
    if value is None:
        return True
    if isinstance(value, str):
        return not value.strip()
    if isinstance(value, Sized):
        return len(value) == 0
    return False


def filled(value: object) -> bool:
    """Return whether ``value`` is not blank.

    Args:
        value: Value to process.

    Returns:
        Whether ``value`` is not blank.
    """
    return not blank(value)


def transform[T, R](
    value: T | None,
    callback: Callable[[T], R],
    default: R | None = None,
) -> R | None:
    """Apply ``callback`` to ``value`` unless it is ``None``.

    Args:
        value: Value to process.
        callback: Callback to invoke.
        default: Value used when no value is supplied.

    Returns:
        ``callback`` to ``value`` unless it is ``None``.
    """
    if value is None:
        return default
    return callback(value)


def head[T](values: Iterable[T], default: T | None = None) -> T | None:
    """Return the first item in ``values`` or ``default`` when empty.

    Args:
        values: Mapping of configuration values.
        default: Value used when no value is supplied.

    Returns:
        The first item in ``values`` or ``default`` when empty.
    """
    return next(iter(values), default)


def last[T](values: Iterable[T], default: T | None = None) -> T | None:
    """Return the last item in ``values`` or ``default`` when empty.

    Args:
        values: Mapping of configuration values.
        default: Value used when no value is supplied.

    Returns:
        The last item in ``values`` or ``default`` when empty.
    """
    items = list(values)
    return items[-1] if items else default
