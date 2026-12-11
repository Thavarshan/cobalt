"""Tests for the Alembic environment and initial migration."""

from __future__ import annotations

import importlib
import logging.config
import sys
from typing import TYPE_CHECKING, Any

import alembic
import sqlalchemy.ext.asyncio as sa_asyncio

from cobalt.database import Base

if TYPE_CHECKING:
    from types import ModuleType

    import pytest

ENV_MODULE = "cobalt.database.migrations.env"
MIGRATION_MODULE = (
    "cobalt.database.migrations.versions."
    "20260101_000000_0001_create_users_table"
)
JOBS_MIGRATION_MODULE = (
    "cobalt.database.migrations.versions.20261211_000000_0002_create_jobs_table"
)
TOKEN_VERSION_MIGRATION_MODULE = (
    "cobalt.database.migrations.versions."
    "20261211_010000_0003_add_token_version_to_users_table"
)
FAILED_JOBS_MIGRATION_MODULE = (
    "cobalt.database.migrations.versions."
    "20261211_010100_0004_create_failed_jobs_table"
)
WORKFLOW_RUNS_MIGRATION_MODULE = (
    "cobalt.database.migrations.versions."
    "20261211_010200_0005_create_workflow_runs_table"
)
RATE_LIMITS_MIGRATION_MODULE = (
    "cobalt.database.migrations.versions."
    "20261211_010300_0006_create_rate_limits_table"
)


class FakeTransaction:
    """Context manager returned by the fake Alembic context."""

    def __enter__(self) -> FakeTransaction:
        """Enter the transaction."""
        return self

    def __exit__(self, *args: object) -> None:
        """Exit the transaction."""
        return


class FakeConfig:
    """Minimal Alembic configuration object."""

    def __init__(self, config_file_name: str | None) -> None:
        """Store the optional configuration file name."""
        self.config_file_name = config_file_name


class FakeContext:
    """Minimal stand-in for the Alembic migration context."""

    def __init__(self, *, offline: bool, config_file_name: str | None) -> None:
        """Create a context in offline or online mode."""
        self.offline = offline
        self.config = FakeConfig(config_file_name)
        self.configured: list[dict[str, Any]] = []
        self.runs = 0

    def is_offline_mode(self) -> bool:
        """Report the configured mode."""
        return self.offline

    def configure(self, **kwargs: Any) -> None:
        """Record configuration calls."""
        self.configured.append(kwargs)

    def begin_transaction(self) -> FakeTransaction:
        """Return a transaction context manager."""
        return FakeTransaction()

    def run_migrations(self) -> None:
        """Record a migration run."""
        self.runs += 1


class FakeConnection:
    """Minimal async connection used by the online path."""

    async def run_sync(self, function: Any) -> None:
        """Run a synchronous migration function."""
        function(self)


class FakeConnect:
    """Async context manager for a fake connection."""

    async def __aenter__(self) -> FakeConnection:
        """Open the connection."""
        return FakeConnection()

    async def __aexit__(self, *args: object) -> None:
        """Close the connection."""
        return


class FakeEngine:
    """Minimal async engine used by the online path."""

    def connect(self) -> FakeConnect:
        """Open a fake connection."""
        return FakeConnect()

    async def dispose(self) -> None:
        """Dispose of the fake engine."""
        return


def load_env(
    monkeypatch: pytest.MonkeyPatch,
    *,
    offline: bool,
    config_file_name: str | None = None,
) -> tuple[ModuleType, FakeContext, list[str]]:
    """Execute the Alembic environment against a fake context."""
    context = FakeContext(
        offline=offline,
        config_file_name=config_file_name,
    )
    events: list[str] = []
    monkeypatch.setattr(alembic, "context", context)

    def fake_create_engine(*args: Any, **kwargs: Any) -> FakeEngine:
        return FakeEngine()

    def fake_file_config(*args: Any, **kwargs: Any) -> None:
        events.append("fileConfig")

    monkeypatch.setattr(
        sa_asyncio,
        "create_async_engine",
        fake_create_engine,
    )
    monkeypatch.setattr(
        logging.config,
        "fileConfig",
        fake_file_config,
    )
    sys.modules.pop(ENV_MODULE, None)
    module = importlib.import_module(ENV_MODULE)
    return module, context, events


def test_env_runs_migrations_offline(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Generate SQL without a database connection."""
    module, context, events = load_env(monkeypatch, offline=True)

    assert module.get_url().startswith("postgresql+psycopg://")
    assert module.target_metadata is Base.metadata
    assert context.runs == 1
    assert context.configured[0]["literal_binds"] is True
    assert events == []


def test_env_runs_migrations_online(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Run migrations through an async engine."""
    _, context, _ = load_env(monkeypatch, offline=False)

    assert context.runs == 1
    assert "connection" in context.configured[0]


def test_env_configures_logging_from_file(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Load logging configuration when an ini file is supplied."""
    _, _, events = load_env(
        monkeypatch,
        offline=True,
        config_file_name="alembic.ini",
    )

    assert events == ["fileConfig"]


class FakeOp:
    """Record schema operations issued by the migration."""

    def __init__(self) -> None:
        """Start with no recorded operations."""
        self.calls: list[tuple[Any, ...]] = []

    def create_table(self, *args: Any, **kwargs: Any) -> None:
        """Record a table creation."""
        self.calls.append(("create_table", *args))

    def create_index(self, *args: Any, **kwargs: Any) -> None:
        """Record an index creation."""
        self.calls.append(("create_index", *args))

    def drop_index(self, *args: Any, **kwargs: Any) -> None:
        """Record an index drop."""
        self.calls.append(("drop_index", *args))

    def drop_table(self, *args: Any, **kwargs: Any) -> None:
        """Record a table drop."""
        self.calls.append(("drop_table", *args))

    def add_column(self, *args: Any, **kwargs: Any) -> None:
        """Record a column addition."""
        self.calls.append(("add_column", *args))

    def drop_column(self, *args: Any, **kwargs: Any) -> None:
        """Record a column drop."""
        self.calls.append(("drop_column", *args))


def test_initial_migration_creates_and_drops_users() -> None:
    """Create the users table on upgrade and drop it on downgrade."""
    module = importlib.import_module(MIGRATION_MODULE)
    operation = FakeOp()
    setattr(module, "op", operation)  # noqa: B010 - keep mypy happy

    module.upgrade()
    module.downgrade()

    names = [call[0] for call in operation.calls]
    assert names == [
        "create_table",
        "create_index",
        "drop_index",
        "drop_table",
    ]
    assert operation.calls[0][1] == "users"


def test_jobs_migration_creates_and_drops_jobs() -> None:
    """Create the jobs table on upgrade and drop it on downgrade."""
    module = importlib.import_module(JOBS_MIGRATION_MODULE)
    operation = FakeOp()
    setattr(module, "op", operation)  # noqa: B010 - keep mypy happy

    module.upgrade()
    module.downgrade()

    names = [call[0] for call in operation.calls]
    assert names == [
        "create_table",
        "create_index",
        "create_index",
        "drop_index",
        "drop_index",
        "drop_table",
    ]
    assert operation.calls[0][1] == "jobs"


def test_token_version_migration_adds_and_drops_column() -> None:
    """Add and drop the users token version column."""
    module = importlib.import_module(TOKEN_VERSION_MIGRATION_MODULE)
    operation = FakeOp()
    setattr(module, "op", operation)  # noqa: B010 - keep mypy happy

    module.upgrade()
    module.downgrade()

    names = [call[0] for call in operation.calls]
    assert names == ["add_column", "drop_column"]
    assert operation.calls[0][1] == "users"


def test_failed_jobs_migration_creates_and_drops_table() -> None:
    """Create and drop the failed jobs table."""
    module = importlib.import_module(FAILED_JOBS_MIGRATION_MODULE)
    operation = FakeOp()
    setattr(module, "op", operation)  # noqa: B010 - keep mypy happy

    module.upgrade()
    module.downgrade()

    names = [call[0] for call in operation.calls]
    assert names == ["create_table", "drop_table"]
    assert operation.calls[0][1] == "failed_jobs"


def test_workflow_runs_migration_creates_and_drops_table() -> None:
    """Create and drop the workflow runs table with its user index."""
    module = importlib.import_module(WORKFLOW_RUNS_MIGRATION_MODULE)
    operation = FakeOp()
    setattr(module, "op", operation)  # noqa: B010 - keep mypy happy

    module.upgrade()
    module.downgrade()

    names = [call[0] for call in operation.calls]
    assert names == [
        "create_table",
        "create_index",
        "drop_index",
        "drop_table",
    ]
    assert operation.calls[0][1] == "workflow_runs"


def test_rate_limits_migration_creates_and_drops_table() -> None:
    """Create and drop the rate limits table."""
    module = importlib.import_module(RATE_LIMITS_MIGRATION_MODULE)
    operation = FakeOp()
    setattr(module, "op", operation)  # noqa: B010 - keep mypy happy

    module.upgrade()
    module.downgrade()

    names = [call[0] for call in operation.calls]
    assert names == ["create_table", "drop_table"]
    assert operation.calls[0][1] == "rate_limits"
