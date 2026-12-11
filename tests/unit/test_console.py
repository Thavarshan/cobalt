"""Tests for console commands."""

# White-box tests exercise console command internals directly.
# pyright: reportPrivateUsage=false

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from cobalt.routes.console import (
    COMMANDS,
    _alembic_config,
    _queue_clear,
    _queue_status,
    _queue_work,
    _seed,
    about,
    key_generate,
    migrate,
    migrate_rollback,
    queue_clear,
    queue_status,
    queue_work,
    seed,
)

if TYPE_CHECKING:
    from pathlib import Path

    import pytest


def test_about_prints_application_information(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Print the application name and environment."""
    about()

    assert capsys.readouterr().out.strip() == "Cobalt (local)"


def test_commands_are_registered() -> None:
    """Expose every console command by name."""
    assert set(COMMANDS) == {
        "about",
        "key:generate",
        "migrate",
        "migrate:rollback",
        "db:seed",
        "queue:status",
        "queue:clear",
    }


def test_key_generate_writes_an_application_key(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Generate a key and store it in the environment file."""
    env_file = tmp_path / ".env"
    env_file.write_text("APP_NAME=Cobalt\nAPP_KEY=\n", encoding="utf-8")
    monkeypatch.setattr("cobalt.routes.console.ENV_FILE", env_file)

    key_generate()

    content = env_file.read_text(encoding="utf-8")
    assert "APP_NAME=Cobalt" in content
    assert "APP_KEY=base64:" in content
    assert "successfully" in capsys.readouterr().out


def test_alembic_config_points_at_project_ini() -> None:
    """Load the project's Alembic configuration."""
    config = _alembic_config()

    assert config.config_file_name is not None
    assert config.config_file_name.endswith("alembic.ini")


def test_migrate_runs_upgrade(monkeypatch: pytest.MonkeyPatch) -> None:
    """Run migrations to the latest revision."""
    calls: list[tuple[Any, str]] = []

    def fake_upgrade(config: Any, revision: str) -> None:
        calls.append((config, revision))

    def fake_config() -> str:
        return "config"

    monkeypatch.setattr("alembic.command.upgrade", fake_upgrade)
    monkeypatch.setattr("cobalt.routes.console._alembic_config", fake_config)

    migrate()

    assert calls == [("config", "head")]


def test_migrate_rollback_runs_downgrade(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Roll back a single migration."""
    calls: list[tuple[Any, str]] = []

    def fake_downgrade(config: Any, revision: str) -> None:
        calls.append((config, revision))

    def fake_config() -> str:
        return "config"

    monkeypatch.setattr("alembic.command.downgrade", fake_downgrade)
    monkeypatch.setattr("cobalt.routes.console._alembic_config", fake_config)

    migrate_rollback()

    assert calls == [("config", "-1")]


def test_seed_reports_success(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Report a completed database seed."""

    async def fake_seed() -> None:
        return None

    monkeypatch.setattr("cobalt.routes.console._seed", fake_seed)

    seed()

    assert "completed successfully" in capsys.readouterr().out


async def test_seed_runs_database_seeder(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Resolve and run the database seeder through the container."""
    events: list[str] = []

    class FakeSeeder:
        async def run(self) -> None:
            events.append("ran")

    class FakeRequest:
        async def __aenter__(self) -> FakeRequest:
            return self

        async def __aexit__(
            self,
            _exc_type: object,
            exc: object,
            _traceback: object,
        ) -> None:
            return None

        async def get(self, dependency: type[Any]) -> FakeSeeder:
            return FakeSeeder()

    class FakeContainer:
        def __call__(self) -> FakeRequest:
            return FakeRequest()

        async def close(self) -> None:
            events.append("closed")

    monkeypatch.setattr(
        "cobalt.bootstrap.create_container",
        lambda: FakeContainer(),
    )

    await _seed()

    assert events == ["ran", "closed"]


def test_queue_work_delegates_to_asyncio(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Run the queue worker with parsed options."""
    calls: list[dict[str, Any]] = []

    async def fake_work(**kwargs: Any) -> None:
        calls.append(kwargs)

    monkeypatch.setattr(
        "cobalt.routes.console._queue_work",
        fake_work,
    )

    queue_work(queue="mail", concurrency=2, once=True)

    assert calls == [{"queue": "mail", "concurrency": 2, "once": True}]


async def test_queue_work_resolves_and_runs_the_worker(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Resolve the worker from the container and shut it down."""
    events: list[tuple[str, Any]] = []

    class FakeWorker:
        async def work(
            self,
            *,
            queue: str | None,
            concurrency: int | None,
            once: bool,
        ) -> None:
            events.append(("work", (queue, concurrency, once)))

    class FakeContainer:
        async def get(self, dependency: type[Any]) -> FakeWorker:
            return FakeWorker()

        async def close(self) -> None:
            events.append(("close", None))

    monkeypatch.setattr(
        "cobalt.bootstrap.create_container",
        lambda: FakeContainer(),
    )

    await _queue_work(queue="mail", concurrency=2, once=True)

    assert events == [
        ("work", ("mail", 2, True)),
        ("close", None),
    ]


def test_queue_status_delegates_to_asyncio(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Run the status command through asyncio."""
    calls: list[str] = []

    async def fake_status() -> None:
        calls.append("status")

    monkeypatch.setattr(
        "cobalt.routes.console._queue_status",
        fake_status,
    )

    queue_status()

    assert calls == ["status"]


async def test_queue_status_prints_the_pending_count(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Read the queue size and print it."""

    class FakeQueue:
        async def size(self) -> int:
            return 3

        async def failed_size(self) -> int:
            return 1

    class FakeContainer:
        async def get(self, dependency: type[Any]) -> FakeQueue:
            return FakeQueue()

        async def close(self) -> None:
            return None

    monkeypatch.setattr(
        "cobalt.bootstrap.create_container",
        lambda: FakeContainer(),
    )

    await _queue_status()

    assert capsys.readouterr().out.strip() == (
        "Pending jobs: 3\nFailed jobs: 1"
    )


def test_queue_clear_delegates_to_asyncio(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Run the clear command through asyncio."""
    calls: list[str] = []

    async def fake_clear() -> None:
        calls.append("clear")

    monkeypatch.setattr(
        "cobalt.routes.console._queue_clear",
        fake_clear,
    )

    queue_clear()

    assert calls == ["clear"]


async def test_queue_clear_prints_the_removed_count(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Clear the queue and print the removed count."""

    class FakeQueue:
        async def clear(self) -> int:
            return 2

    class FakeContainer:
        async def get(self, dependency: type[Any]) -> FakeQueue:
            return FakeQueue()

        async def close(self) -> None:
            return None

    monkeypatch.setattr(
        "cobalt.bootstrap.create_container",
        lambda: FakeContainer(),
    )

    await _queue_clear()

    assert capsys.readouterr().out.strip() == "Removed 2 job(s)."
