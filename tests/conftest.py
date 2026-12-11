"""Shared pytest fixtures.

The suite runs against a real Postgres database named after the configured
application database with a ``_test`` suffix (for example ``cobalt_test``),
created on demand and truncated between tests.
"""

# Dishka overloads are partially unknown under strict mode.
# pyright: reportUnknownVariableType=false

from __future__ import annotations

import os
import re
from collections.abc import AsyncIterator  # noqa: TC003 - Dishka reads it
from typing import TYPE_CHECKING, Any

import httpx
import pytest
from dishka import Scope, provide
from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    create_async_engine,
)

from cobalt.app.exceptions.error_handler import default_exception_handlers
from cobalt.app.http.middleware import default_middleware
from cobalt.app.models import (
    FailedJobRecord,
    JobRecord,
    RateLimitRecord,
    User,
    WorkflowRunRecord,
)
from cobalt.app.providers.database import DatabaseServiceProvider
from cobalt.bootstrap.app import Application
from cobalt.config import Config, load_config
from cobalt.database import Base, build_database_url
from cobalt.routes import api_router

# Referencing every model registers them on the metadata.
_REGISTERED_MODELS = (
    FailedJobRecord,
    JobRecord,
    RateLimitRecord,
    User,
    WorkflowRunRecord,
)

# Keep tests independent from any local .env file while exercising the
# application-key fallback used by the JWT service.
os.environ["APP_KEY"] = (
    "base64:dGVzdC1vbmx5LWFwcC1rZXktZm9yLWNvYmFsdC10ZXN0cw=="
)
os.environ["JWT_SECRET"] = ""

if TYPE_CHECKING:
    from fastapi import FastAPI


def _connection() -> dict[str, Any]:
    """Return the configured default database connection mapping."""
    config = load_config()
    name = str(config.get("database.default", "postgres"))
    return dict(config.get(f"database.connections.{name}"))


def _test_database_name() -> str:
    """Derive the test database name from the configured database."""
    database = str(_connection()["database"])
    return database if database.endswith("_test") else f"{database}_test"


async def _ensure_test_database() -> None:
    """Create the test database if it does not exist yet."""
    test_database = _test_database_name()
    if re.fullmatch(r"[A-Za-z0-9_]+", test_database) is None:
        message = f"Unsafe test database name: {test_database}"
        raise RuntimeError(message)
    maintenance = create_async_engine(
        build_database_url({**_connection(), "database": "postgres"}),
        isolation_level="AUTOCOMMIT",
    )
    async with maintenance.connect() as connection:
        exists = await connection.scalar(
            text("SELECT 1 FROM pg_database WHERE datname = :name"),
            {"name": test_database},
        )
        if not exists:
            await connection.execute(
                text(f'CREATE DATABASE "{test_database}"'),
            )
    await maintenance.dispose()


class TestDatabaseProvider(DatabaseServiceProvider):
    """Override the application database with the shared test engine."""

    def __init__(self, engine: AsyncEngine) -> None:
        """Store the test engine that requests should use."""
        super().__init__()
        self._engine = engine

    @provide(scope=Scope.APP)
    def engine(self) -> AsyncEngine:
        """Return the shared test engine."""
        return self._engine


@pytest.fixture(scope="session")
async def engine() -> AsyncIterator[AsyncEngine]:
    """Create the test database engine with a fresh schema."""
    await _ensure_test_database()
    connection = {**_connection(), "database": _test_database_name()}
    engine = create_async_engine(
        build_database_url(connection),
        pool_pre_ping=True,
    )
    async with engine.begin() as connection_:
        await connection_.run_sync(Base.metadata.drop_all)
        await connection_.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()


@pytest.fixture(autouse=True)
async def _reset_database(engine: AsyncEngine) -> None:
    """Empty every table before each test."""
    tables = ", ".join(sorted(Base.metadata.tables))
    async with engine.begin() as connection:
        await connection.execute(
            text(f"TRUNCATE TABLE {tables} RESTART IDENTITY CASCADE"),
        )


@pytest.fixture
async def session(engine: AsyncEngine) -> AsyncIterator[AsyncSession]:
    """Provide a session bound to the test database."""
    async with AsyncSession(engine, expire_on_commit=False) as session:
        yield session
        await session.rollback()


@pytest.fixture
def jwt_config() -> Config:
    """Provide a deterministic JWT configuration."""
    return Config(
        {
            "auth": {
                "default": "api",
                "guards": {
                    "api": {
                        "secret": "test-secret-test-secret-test-secret",
                        "algorithm": "HS256",
                        "ttl": 3600,
                        "issuer": "cobalt",
                    },
                },
            },
        },
    )


@pytest.fixture
async def application(engine: AsyncEngine) -> AsyncIterator[FastAPI]:
    """Build the application against the test database."""
    app = (
        Application.configure()
        .with_routing(api=api_router(), health=("/health", "/up"))
        .with_middleware(*default_middleware())
        .with_exceptions(default_exception_handlers())
        .with_providers(TestDatabaseProvider(engine))
        .create()
    )
    yield app
    await app.state.container.close()


@pytest.fixture
async def client(
    application: FastAPI,
) -> AsyncIterator[httpx.AsyncClient]:
    """Provide an HTTP client bound to the test application."""
    transport = httpx.ASGITransport(app=application)
    async with httpx.AsyncClient(
        transport=transport,
        base_url="http://test",
    ) as client:
        yield client
