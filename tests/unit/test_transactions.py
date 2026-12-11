"""Tests for transaction support helpers."""

import pytest
from sqlalchemy.exc import IntegrityError

from cobalt.app.exceptions import EmailAlreadyRegisteredError
from cobalt.app.support.transactions import translating_integrity_errors


async def test_translating_integrity_errors_passes_through_success() -> None:
    """Let a successful block complete unchanged."""
    reached = False

    async with translating_integrity_errors(
        lambda: EmailAlreadyRegisteredError("ada@example.com"),
    ):
        reached = True

    assert reached


async def test_translating_integrity_errors_maps_integrity_errors() -> None:
    """Map an integrity error to the caller's domain error."""
    with pytest.raises(EmailAlreadyRegisteredError) as raised:
        async with translating_integrity_errors(
            lambda: EmailAlreadyRegisteredError("ada@example.com"),
        ):
            raise IntegrityError("INSERT", {}, Exception("duplicate"))

    assert isinstance(raised.value.__cause__, IntegrityError)


async def test_translating_integrity_errors_propagates_other_errors() -> None:
    """Let non-integrity errors propagate unchanged."""
    with pytest.raises(RuntimeError, match="boom"):
        async with translating_integrity_errors(
            lambda: EmailAlreadyRegisteredError("ada@example.com"),
        ):
            raise RuntimeError("boom")
