"""AI service provider.

This module implements the aI service provider.
"""

# Dishka overloads are partially unknown under strict mode.
# pyright: reportUnknownVariableType=false

from __future__ import annotations

from collections.abc import AsyncGenerator  # noqa: TC003 - Dishka reads it
from typing import Any

from dishka import Provider, Scope, provide
from langgraph.checkpoint.base import (  # noqa: TC002 - Dishka reads it
    BaseCheckpointSaver,
)
from langgraph.checkpoint.memory import MemorySaver
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

from cobalt.app.ai.factory import LangChainChatModelFactory
from cobalt.app.contracts.cache import Cache  # noqa: TC001 - Dishka reads it
from cobalt.app.contracts.chat_model import (  # noqa: TC001 - Dishka reads it
    ChatModelFactory,
)
from cobalt.app.contracts.workflow_run_repository import (  # noqa: TC001 - Dishka reads it
    WorkflowRunRepository,
)
from cobalt.app.contracts.workflow_runner import (  # noqa: TC001 - Dishka reads it
    WorkflowRunner,
)
from cobalt.app.repositories.workflow_run import SqlWorkflowRunRepository
from cobalt.app.services.model_catalog import (  # noqa: TC001 - Dishka reads it
    ModelCatalog,
)
from cobalt.app.services.workflow import WorkflowService
from cobalt.config import Config  # noqa: TC001 - Dishka reads it
from cobalt.database import build_database_url


def postgres_checkpoint_url(config: Config) -> str:
    """Build a libpq connection string for the Postgres checkpointer.

    Args:
        config: Application configuration.

    Returns:
        A libpq connection string for the Postgres checkpointer.
    """
    name = config.get_str("database.default", "postgres")
    connection = config.get(f"database.connections.{name}")
    url = build_database_url(connection)
    scheme, separator, rest = url.partition("://")
    return f"{scheme.split('+')[0]}{separator}{rest}"


class AiServiceProvider(Provider):
    """Bind chat models, checkpointing and workflow execution.

    The chat models, checkpointing and workflow execution is bound.
    """

    @provide(scope=Scope.APP)
    def chat_model_factory(
        self,
        config: Config,
        catalog: ModelCatalog,
        cache: Cache,
    ) -> ChatModelFactory:
        """Expose the LangChain factory through its contract.

        Args:
            config: Application configuration.
            catalog: Model catalog.
            cache: Cache holding chat completions.

        Returns:
            The LangChain factory through its contract.
        """
        return LangChainChatModelFactory(
            config,
            catalog,
            cache=cache,
            ai_ttl=config.get_int("cache.ai_ttl", 3600),
        )

    @provide(scope=Scope.APP)
    async def checkpointer(
        self,
        config: Config,
    ) -> AsyncGenerator[BaseCheckpointSaver[Any], None]:
        """Provide the configured graph checkpointer.

        Args:
            config: Application configuration.

        Returns:
            The configured graph checkpointer.
        """
        if config.get_str("ai.checkpoint", "memory").lower() == "postgres":
            async with AsyncPostgresSaver.from_conn_string(
                postgres_checkpoint_url(config),
            ) as saver:
                await saver.setup()
                yield saver
        else:
            yield MemorySaver()

    workflow_runs = provide(SqlWorkflowRunRepository, scope=Scope.REQUEST)

    @provide(scope=Scope.REQUEST)
    def workflow_run_repository(
        self,
        repository: SqlWorkflowRunRepository,
    ) -> WorkflowRunRepository:
        """Expose the SQL workflow run repository through its contract.

        Args:
            repository: Repository dependency.

        Returns:
            The SQL workflow run repository through its contract.
        """
        return repository

    workflow_service = provide(WorkflowService, scope=Scope.REQUEST)

    @provide(scope=Scope.REQUEST)
    def workflow_runner(self, service: WorkflowService) -> WorkflowRunner:
        """Expose the workflow service through its contract.

        Args:
            service: Workflow service supplied by the caller.

        Returns:
            The workflow service through its contract.
        """
        return service
