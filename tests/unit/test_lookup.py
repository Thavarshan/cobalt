"""Tests for lookup helpers."""

import pytest

from cobalt.app.exceptions import UserNotFoundError
from cobalt.app.support.lookup import require_found


def test_require_found_returns_the_record() -> None:
    """Return the record when one was found."""
    record = object()

    assert require_found(record, lambda: UserNotFoundError(1)) is record


def test_require_found_raises_the_factory_error() -> None:
    """Raise the factory's error when the record is missing."""
    with pytest.raises(UserNotFoundError, match="User 99 not found"):
        require_found(None, lambda: UserNotFoundError(99))
