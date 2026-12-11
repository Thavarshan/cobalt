"""Tests for the console entry point."""

import sys
from typing import Any

import pytest

from cobalt import __main__ as entry
from cobalt.__main__ import main, serve


def test_serve_delegates_to_uvicorn(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Run the ASGI factory with uvicorn."""
    calls: list[dict[str, Any]] = []

    def fake_run(*args: Any, **kwargs: Any) -> None:
        calls.append({"args": args, **kwargs})

    monkeypatch.setattr("uvicorn.run", fake_run)

    serve("127.0.0.1", 9000, reload=True)

    assert calls == [
        {
            "args": ("cobalt.bootstrap.app:create_app",),
            "factory": True,
            "host": "127.0.0.1",
            "port": 9000,
            "reload": True,
        },
    ]


def test_main_dispatches_serve(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Parse serve options and start the server."""
    calls: list[tuple[str, int, bool]] = []

    def fake_serve(host: str, port: int, *, reload: bool) -> None:
        calls.append((host, port, reload))

    monkeypatch.setattr(entry, "serve", fake_serve)
    monkeypatch.setattr(
        sys,
        "argv",
        ["cobalt", "serve", "--host", "127.0.0.1", "--port", "9000"],
    )

    main()

    assert calls == [("127.0.0.1", 9000, False)]


def test_main_dispatches_command(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Dispatch a registered console command."""
    calls: list[str] = []

    def fake_about() -> None:
        calls.append("about")

    monkeypatch.setattr(entry, "COMMANDS", {"about": fake_about})
    monkeypatch.setattr(sys, "argv", ["cobalt", "about"])

    main()

    assert calls == ["about"]


def test_main_dispatches_queue_work(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Parse queue worker options and start the worker."""
    calls: list[dict[str, Any]] = []

    def fake_queue_work(**kwargs: Any) -> None:
        calls.append(kwargs)

    monkeypatch.setattr(entry, "queue_work", fake_queue_work)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "cobalt",
            "queue:work",
            "--queue",
            "mail",
            "--concurrency",
            "2",
            "--once",
        ],
    )

    main()

    assert calls == [{"queue": "mail", "concurrency": 2, "once": True}]


def test_main_prints_help_without_command(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Print usage when no command is supplied."""
    monkeypatch.setattr(sys, "argv", ["cobalt"])

    main()

    assert "usage: cobalt" in capsys.readouterr().out
