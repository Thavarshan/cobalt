"""Tests for the attempt helper."""

import asyncio

import pytest

from cobalt.app.support.attempt import Err, Ok, attempt


async def succeed() -> int:
    """Return a fixed successful value."""
    return 42


async def succeed_with_none() -> None:
    """Return ``None`` as a successful value."""
    return None


async def fail(error: BaseException) -> int:
    """Raise ``error``."""
    raise error


async def test_returns_value() -> None:
    """Wrap a successful result in ``Ok``."""
    result = await attempt(succeed(), catch=ValueError)

    assert isinstance(result, Ok)
    assert result.value == 42


async def test_none_is_a_successful_value() -> None:
    """Distinguish a ``None`` success from a failure."""
    result = await attempt(succeed_with_none(), catch=ValueError)

    assert isinstance(result, Ok)
    assert result.value is None


async def test_returns_expected_error() -> None:
    """Wrap a matching failure in ``Err``."""
    error = ValueError("invalid")

    result = await attempt(fail(error), catch=ValueError)

    assert isinstance(result, Err)
    assert result.error is error


async def test_returns_errors_from_a_tuple_of_types() -> None:
    """Catch any of the supplied exception types."""
    error = KeyError("missing")

    result = await attempt(fail(error), catch=(ValueError, KeyError))

    assert result == Err(error)


async def test_returns_subclass_errors() -> None:
    """Catch failures raised as subclasses of the expected type."""
    error = FileNotFoundError("missing")

    result = await attempt(fail(error), catch=OSError)

    assert result == Err(error)


@pytest.mark.parametrize(
    "error",
    [KeyError("missing"), TypeError("bug"), asyncio.CancelledError()],
)
async def test_propagates_other_errors(error: BaseException) -> None:
    """Let failures outside ``catch`` propagate to the caller."""
    with pytest.raises(type(error)):
        await attempt(fail(error), catch=ValueError)
