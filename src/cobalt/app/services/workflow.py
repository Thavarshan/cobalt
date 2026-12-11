"""AI workflow service.

This module implements the aI workflow service.
"""

# LangGraph compiled-graph types are partially unknown under strict mode.
# pyright: reportUnknownMemberType=false

from __future__ import annotations

from typing import TYPE_CHECKING, Any
from uuid import uuid4

from langgraph.checkpoint.base import (
    BaseCheckpointSaver,  # noqa: TC002 - Dishka reads it
)

from cobalt.app.ai.graph import build_workflow_graph
from cobalt.app.contracts.chat_model import (  # noqa: TC001 - Dishka reads it
    ChatModelFactory,
)
from cobalt.app.contracts.workflow_run_repository import (  # noqa: TC001 - Dishka reads it
    WorkflowRunRepository,
)
from cobalt.app.contracts.workflow_runner import WorkflowRunner
from cobalt.app.exceptions.workflow_run_not_found_error import (
    WorkflowRunNotFoundError,
)
from cobalt.app.support.lookup import require_found

if TYPE_CHECKING:
    from uuid import UUID


class WorkflowService(WorkflowRunner):
    """Run LangGraph workflows backed by configured chat models.

    Attributes:
        _models: Chat model factory supplied by the caller.
        _checkpointer: Base checkpoint saver supplied by the caller.
        _runs: Workflow run repository.
    """

    def __init__(
        self,
        models: ChatModelFactory,
        checkpointer: BaseCheckpointSaver[Any],
        runs: WorkflowRunRepository,
    ) -> None:
        """Store the chat model factory, checkpointer and run store.

        Args:
            models: Chat model factory supplied by the caller.
            checkpointer: Base checkpoint saver supplied by the caller.
            runs: Workflow run repository.
        """
        self._models = models
        self._checkpointer = checkpointer
        self._runs = runs

    async def run(
        self,
        *,
        prompt: str,
        model: str | None = None,
        run_id: UUID,
    ) -> str:
        """Run the workflow graph for ``prompt`` and persist its outcome.

        Args:
            prompt: Prompt text sent to the model.
            model: Model name.
            run_id: Identifier of the workflow run.

        Returns:
            The workflow graph for ``prompt`` and persist its outcome.
        """
        record = require_found(
            await self._runs.find(run_id),
            lambda: WorkflowRunNotFoundError(str(run_id)),
        )
        record.status = "running"
        await self._runs.save(record)
        try:
            graph = build_workflow_graph(
                self._models.create(model),
                self._checkpointer,
            )
            result = await graph.ainvoke(
                {"prompt": prompt, "response": ""},
                config={"configurable": {"thread_id": uuid4().hex}},
            )
        except Exception as exc:
            record.status = "failed"
            record.error = f"{type(exc).__name__}: {exc}"
            await self._runs.save(record)
            raise

        response = str(result["response"])
        record.response = response
        record.status = "completed"
        await self._runs.save(record)
        return response
