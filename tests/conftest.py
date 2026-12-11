"""Shared pytest fixtures."""

from __future__ import annotations

import os
from collections.abc import AsyncIterator  # noqa: TC003 - Dishka reads it
from typing import TYPE_CHECKING

import httpx
import pytest
from dishka import Provider, Scope, provide
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    create_async_engine,
)
from sqlalchemy.pool import StaticPool

from cobalt.app.exceptions.error_handler import default_exception_handlers
from cobalt.app.http.middleware import default_middleware
from cobalt.app.models import User  # noqa: F401 - registers the model
from cobalt.bootstrap.app import Application
from cobalt.config import Config
from cobalt.database import Base
from cobalt.routes import api_router

# Keep tests independent from any local .env file while exercising the
# application-key fallback used by the JWT service.
os.environ["APP_KEY"] = (
    "base64:dGVzdC1vbmx5LWFwcC1rZXktZm9yLWNvYmFsdC10ZXN0cw=="
)
os.environ["JWT_SECRET"] = ""

if TYPE_CHECKING:
    from fastapi import FastAPI


class TestDatabaseProvider(Provider):
    """Override the application database with an in-memory SQLite engine."""

    def __init__(self, engine: AsyncEngine) -> None:
        """Store the engine that requests should use."""
        super().__init__()
        self._engine = engine

    @provide(scope=Scope.APP)
    def engine(self) -> AsyncEngine:
        """Return the shared test engine."""
        return self._engine

    @provide(scope=Scope.REQUEST)
    async def session(
        self,
        engine: AsyncEngine,
    ) -> AsyncIterator[AsyncSession]:
        """Open a request-scoped test session."""
        async with AsyncSession(engine, expire_on_commit=False) as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise


@pytest.fixture
async def engine() -> AsyncIterator[AsyncEngine]:
    """Create an in-memory database with the schema applied."""
    engine = create_async_engine(
        "sqlite+aiosqlite://",
        poolclass=StaticPool,
    )
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()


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
