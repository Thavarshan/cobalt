"""Tests for console commands."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from cobalt.routes.console import (
    COMMANDS,
    _alembic_config,
    _seed,
    about,
    migrate,
    migrate_rollback,
    seed,
)

if TYPE_CHECKING:
    import pytest


def test_about_prints_application_information(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Print the application name and environment."""
    about()

    assert capsys.readouterr().out.strip() == "Cobalt (local)"


def test_commands_are_registered() -> None:
    """Expose every console command by name."""
    assert set(COMMANDS) == {"about", "migrate", "migrate:rollback", "db:seed"}


def test_alembic_config_points_at_project_ini() -> None:
    """Load the project's Alembic configuration."""
    config = _alembic_config()

    assert config.config_file_name is not None
    assert config.config_file_name.endswith("alembic.ini")


def test_migrate_runs_upgrade(monkeypatch: pytest.MonkeyPatch) -> None:
    """Run migrations to the latest revision."""
    calls: list[tuple[Any, str]] = []
    monkeypatch.setattr(
        "alembic.command.upgrade",
        lambda config, revision: calls.append((config, revision)),
    )
    monkeypatch.setattr(
        "cobalt.routes.console._alembic_config",
        lambda: "config",
    )

    migrate()

    assert calls == [("config", "head")]


def test_migrate_rollback_runs_downgrade(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Roll back a single migration."""
    calls: list[tuple[Any, str]] = []
    monkeypatch.setattr(
        "alembic.command.downgrade",
        lambda config, revision: calls.append((config, revision)),
    )
    monkeypatch.setattr(
        "cobalt.routes.console._alembic_config",
        lambda: "config",
    )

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
            exc_type: object,
            exc: object,
            traceback: object,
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
