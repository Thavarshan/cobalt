"""Database service provider.

This module implements the database service provider.
"""

# Dishka overloads are partially unknown under strict mode.
# pyright: reportUnknownVariableType=false

from __future__ import annotations

from collections.abc import AsyncGenerator  # noqa: TC003 - Dishka reads it

from dishka import Provider, Scope, provide
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    create_async_engine,
)

from cobalt.app.contracts.rate_limit import (  # noqa: TC001 - Dishka reads it
    RateLimiter,
)
from cobalt.app.repositories.rate_limit import SqlRateLimitRepository
from cobalt.config import Config  # noqa: TC001 - Dishka reads it
from cobalt.database import build_database_url
from cobalt.database.factories.user import UserFactory
from cobalt.database.seeders.database_seeder import DatabaseSeeder
from cobalt.database.seeders.users import UserSeeder


class DatabaseServiceProvider(Provider):
    """Binds the database engine and request-scoped sessions.

    The database engine and request-scoped sessions is bound.
    """

    @provide(scope=Scope.APP)
    def engine(self, config: Config) -> AsyncEngine:
        """Create the shared async engine from configuration.

        Args:
            config: Application configuration.

        Returns:
            The shared async engine from configuration.
        """
        name = config.get_str("database.default", "postgres")
        connection = config.get(f"database.connections.{name}")
        return create_async_engine(
            build_database_url(connection),
            echo=config.get_bool("database.echo"),
            pool_size=int(connection["pool_size"]),
            max_overflow=int(connection["max_overflow"]),
            pool_pre_ping=True,
        )

    @provide(scope=Scope.REQUEST)
    async def session(
        self,
        engine: AsyncEngine,
    ) -> AsyncGenerator[AsyncSession, None]:
        """Open a request-scoped session, committing on success.

        Args:
            engine: Async database engine.

        Returns:
            A request-scoped session, committing on success.
        """
        async with AsyncSession(engine, expire_on_commit=False) as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise

    user_factory = provide(UserFactory, scope=Scope.REQUEST)
    user_seeder = provide(UserSeeder, scope=Scope.REQUEST)
    database_seeder = provide(DatabaseSeeder, scope=Scope.REQUEST)
    rate_limits = provide(SqlRateLimitRepository, scope=Scope.REQUEST)

    @provide(scope=Scope.REQUEST)
    def rate_limiter(
        self,
        repository: SqlRateLimitRepository,
    ) -> RateLimiter:
        """Expose the SQL rate limiter through its contract.

        Args:
            repository: Repository dependency.

        Returns:
            The SQL rate limiter through its contract.
        """
        return repository
