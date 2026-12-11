"""Tests for garbage collection helpers."""

import gc
from typing import Any

import pytest

from cobalt.app.support.garbage import (
    collect_garbage,
    collect_garbage_async,
    configure_garbage,
    freeze_garbage,
    tune_garbage,
)
from cobalt.config import Config


def record_thresholds(seen: list[tuple[int, ...]]) -> Any:
    """Return a set_threshold stand-in recording its arguments."""

    def fake(*args: int) -> None:
        seen.append(args)

    return fake


def record_freeze(calls: list[bool]) -> Any:
    """Return a freeze stand-in recording its invocation."""

    def fake() -> None:
        calls.append(True)

    return fake


def fake_collect(generation: int = 2) -> int:
    """Return a fixed collected count."""
    return 5


def test_collect_garbage_returns_collected_count(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Return the collector's count for the requested generation."""
    seen: list[int] = []

    def fake_collect(generation: int = 2) -> int:
        seen.append(generation)
        return 3

    monkeypatch.setattr(gc, "collect", fake_collect)

    assert collect_garbage() == 3
    assert collect_garbage(0) == 3
    assert seen == [2, 0]


async def test_collect_garbage_async_returns_collected_count(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Run the collection off the event loop and return its count."""
    monkeypatch.setattr(gc, "collect", fake_collect)

    assert await collect_garbage_async() == 5


def test_tune_garbage_sets_thresholds(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Apply explicit and default generational thresholds."""
    seen: list[tuple[int, ...]] = []
    monkeypatch.setattr(
        gc,
        "set_threshold",
        record_thresholds(seen),
    )

    tune_garbage((100, 5, 5))
    tune_garbage()

    assert seen == [(100, 5, 5), (700, 10, 10)]


def test_freeze_garbage_freezes_tracked_objects(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Freeze currently tracked objects."""
    calls: list[bool] = []
    monkeypatch.setattr(gc, "freeze", record_freeze(calls))

    freeze_garbage()

    assert calls == [True]


def test_configure_garbage_applies_configuration(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Tune and freeze from configuration when enabled."""
    tuned: list[tuple[int, ...]] = []
    frozen: list[bool] = []
    monkeypatch.setattr(
        gc,
        "set_threshold",
        record_thresholds(tuned),
    )
    monkeypatch.setattr(gc, "freeze", record_freeze(frozen))

    configure_garbage(
        Config(
            {
                "gc": {
                    "enabled": True,
                    "freeze_on_start": True,
                    "threshold0": 100,
                    "threshold1": 5,
                    "threshold2": 5,
                },
            },
        ),
    )

    assert tuned == [(100, 5, 5)]
    assert frozen == [True]


def test_configure_garbage_skips_freeze_when_not_configured(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Tune without freezing when freeze_on_start is off."""
    tuned: list[tuple[int, ...]] = []
    frozen: list[bool] = []
    monkeypatch.setattr(
        gc,
        "set_threshold",
        record_thresholds(tuned),
    )
    monkeypatch.setattr(gc, "freeze", record_freeze(frozen))

    configure_garbage(
        Config({"gc": {"enabled": True, "freeze_on_start": False}}),
    )

    assert tuned == [(700, 10, 10)]
    assert frozen == []


def test_configure_garbage_skips_everything_when_disabled(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Do nothing when garbage collection tuning is disabled."""
    tuned: list[tuple[int, ...]] = []
    frozen: list[bool] = []
    monkeypatch.setattr(
        gc,
        "set_threshold",
        record_thresholds(tuned),
    )
    monkeypatch.setattr(gc, "freeze", record_freeze(frozen))

    configure_garbage(Config({"gc": {"enabled": False}}))

    assert tuned == []
    assert frozen == []
