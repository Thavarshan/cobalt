"""AI workflow service."""

from __future__ import annotations

from typing import Any
from uuid import uuid4

from langgraph.checkpoint.base import (
    BaseCheckpointSaver,  # noqa: TC002 - Dishka reads it
)

from cobalt.app.ai.graph import build_workflow_graph
from cobalt.app.contracts.chat_model import (  # noqa: TC001 - Dishka reads it
    ChatModelFactory,
)


class WorkflowService:
    """Run LangGraph workflows backed by configured chat models."""

    def __init__(
        self,
        models: ChatModelFactory,
        checkpointer: BaseCheckpointSaver[Any],
    ) -> None:
        """Store the chat model factory and graph checkpointer."""
        self._models = models
        self._checkpointer = checkpointer

    async def run(
        self,
        *,
        prompt: str,
        model: str | None = None,
    ) -> str:
        """Run the workflow graph for ``prompt`` and return its response."""
        graph = build_workflow_graph(
            self._models.create(model),
            self._checkpointer,
        )
        result = await graph.ainvoke(
            {"prompt": prompt, "response": ""},
            config={"configurable": {"thread_id": uuid4().hex}},
        )
        return str(result["response"])
