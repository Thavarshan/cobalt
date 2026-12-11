"""Tests for Laravel-style helpers."""

import pytest
from starlette.exceptions import HTTPException

from cobalt.app.support.helpers import (
    abort,
    abort_if,
    abort_unless,
    blank,
    filled,
    head,
    last,
    once,
    retry,
    retry_async,
    tap,
    transform,
)


def test_tap_returns_the_value_without_a_callback() -> None:
    """Return the value unchanged when no callback is supplied."""
    value = object()

    assert tap(value) is value


def test_tap_invokes_the_callback() -> None:
    """Call the callback and still return the original value."""
    seen: list[int] = []
    value = tap(42, seen.append)

    assert value == 42
    assert seen == [42]


def test_once_caches_results_by_argument() -> None:
    """Run the wrapped function once per argument combination."""
    calls: list[int] = []

    @once
    def double(value: int) -> int:
        calls.append(value)
        return value * 2

    assert double(2) == 4
    assert double(2) == 4
    assert double(3) == 6
    assert calls == [2, 3]


def test_retry_returns_the_first_success() -> None:
    """Return immediately when the callback succeeds."""
    assert retry(3, lambda: "ok") == "ok"


def test_retry_retries_until_success(monkeypatch: pytest.MonkeyPatch) -> None:
    """Retry failures after sleeping for the configured delay."""
    calls: list[int] = []
    sleeps: list[float] = []
    monkeypatch.setattr("cobalt.app.support.helpers.sleep", sleeps.append)

    def flaky() -> str:
        calls.append(1)
        if len(calls) < 3:
            raise RuntimeError("temporary")
        return "ok"

    assert retry(3, flaky, delay=0.5) == "ok"
    assert len(calls) == 3
    assert sleeps == [0.5, 0.5]


def test_retry_raises_after_exhausting_attempts() -> None:
    """Re-raise the final error when every attempt fails."""
    calls: list[int] = []

    def fail() -> None:
        calls.append(1)
        raise RuntimeError("boom")

    with pytest.raises(RuntimeError, match="boom"):
        retry(2, fail)

    assert len(calls) == 2


def test_retry_honours_the_should_retry_predicate() -> None:
    """Retry errors accepted by the predicate."""
    calls: list[int] = []

    def flaky() -> str:
        calls.append(1)
        if len(calls) == 1:
            raise ValueError("temporary")
        return "ok"

    result = retry(
        3,
        flaky,
        should_retry=lambda error: isinstance(error, ValueError),
    )

    assert result == "ok"
    assert len(calls) == 2


def test_retry_stops_when_should_retry_rejects_the_error() -> None:
    """Re-raise errors rejected by the predicate."""

    def fail() -> None:
        raise RuntimeError("fatal")

    with pytest.raises(RuntimeError, match="fatal"):
        retry(3, fail, should_retry=lambda _: False)


def test_retry_requires_a_positive_attempt_count() -> None:
    """Reject attempt counts below one."""
    with pytest.raises(ValueError, match="at least 1"):
        retry(0, lambda: None)


async def test_retry_async_returns_the_first_success() -> None:
    """Return immediately when the async callback succeeds."""
    assert await retry_async(3, lambda: _value("ok")) == "ok"


async def test_retry_async_retries_until_success() -> None:
    """Retry async failures with a delay."""
    calls: list[int] = []

    async def flaky() -> str:
        calls.append(1)
        if len(calls) < 2:
            raise RuntimeError("temporary")
        return "ok"

    assert await retry_async(3, flaky, delay=0.001) == "ok"
    assert len(calls) == 2


async def test_retry_async_raises_after_exhausting_attempts() -> None:
    """Re-raise the final async error when every attempt fails."""

    async def fail() -> None:
        raise RuntimeError("boom")

    with pytest.raises(RuntimeError, match="boom"):
        await retry_async(2, fail)


async def test_retry_async_honours_the_should_retry_predicate() -> None:
    """Retry async errors accepted by the predicate."""
    calls: list[int] = []

    async def flaky() -> str:
        calls.append(1)
        if len(calls) == 1:
            raise ValueError("temporary")
        return "ok"

    result = await retry_async(
        3,
        flaky,
        should_retry=lambda error: isinstance(error, ValueError),
    )

    assert result == "ok"
    assert len(calls) == 2


async def test_retry_async_stops_when_rejected() -> None:
    """Re-raise async errors rejected by the predicate."""

    async def fail() -> None:
        raise RuntimeError("fatal")

    with pytest.raises(RuntimeError, match="fatal"):
        await retry_async(3, fail, should_retry=lambda _: False)


async def test_retry_async_requires_a_positive_attempt_count() -> None:
    """Reject async attempt counts below one."""
    with pytest.raises(ValueError, match="at least 1"):
        await retry_async(0, lambda: _value(None))


def test_abort_raises_an_http_exception() -> None:
    """Use a default detail derived from the status code."""
    with pytest.raises(HTTPException) as raised:
        abort(403)

    assert raised.value.status_code == 403
    assert raised.value.detail == "HTTP 403"


def test_abort_uses_the_message_and_headers() -> None:
    """Pass the supplied message and headers to the exception."""
    with pytest.raises(HTTPException) as raised:
        abort(404, "Missing.", headers={"X-Reason": "gone"})

    assert raised.value.detail == "Missing."
    assert raised.value.headers == {"X-Reason": "gone"}


def test_abort_if_aborts_on_truthy_conditions() -> None:
    """Raise when the condition is truthy."""
    with pytest.raises(HTTPException):
        abort_if(condition=True, status_code=409)


def test_abort_if_allows_falsy_conditions() -> None:
    """Continue when the condition is falsy."""
    abort_if(condition=False, status_code=409)


def test_abort_unless_aborts_on_falsy_conditions() -> None:
    """Raise when the condition is falsy."""
    with pytest.raises(HTTPException):
        abort_unless(condition=False, status_code=409)


def test_abort_unless_allows_truthy_conditions() -> None:
    """Continue when the condition is truthy."""
    abort_unless(condition=True, status_code=409)


@pytest.mark.parametrize(
    "value",
    [None, "", "   ", [], {}, (), set(), b""],
)
def test_blank_values(value: object) -> None:
    """Treat null, whitespace and empty collections as blank."""
    assert blank(value)


@pytest.mark.parametrize(
    "value",
    [0, False, "0", "value", [0], b"x", object()],
)
def test_filled_values(value: object) -> None:
    """Treat zero, false and non-empty values as filled."""
    assert filled(value)
    assert not blank(value)


def test_transform_calls_the_callback_for_present_values() -> None:
    """Transform values that are not ``None``."""

    def double(value: int) -> int:
        return value * 2

    assert transform(2, double) == 4


def test_transform_returns_the_default_for_none() -> None:
    """Skip the callback for ``None`` and use the default."""

    def double(value: int) -> int:
        return value * 2

    assert transform(None, double, default=7) == 7


def test_head_returns_the_first_item() -> None:
    """Return the first item from an iterable."""
    assert head([1, 2, 3]) == 1


def test_head_returns_the_default_for_empty_input() -> None:
    """Return the default when the iterable is empty."""
    assert head([], 9) == 9


def test_last_returns_the_last_item() -> None:
    """Return the last item from an iterable."""
    assert last([1, 2, 3]) == 3


def test_last_returns_the_default_for_empty_input() -> None:
    """Return the default when the iterable is empty."""
    assert last([], 9) == 9


async def _value[T](value: T) -> T:
    """Return ``value`` from a coroutine."""
    return value
