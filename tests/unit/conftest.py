"""Fixtures for unit tests."""

import pytest

from tests.unit.fakes import RecordingDispatcher


@pytest.fixture
def dispatcher() -> RecordingDispatcher:
    """Provide a dispatcher that records emitted events."""
    return RecordingDispatcher()
