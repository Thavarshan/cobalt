"""LangGraph workflow graph.

This module implements the langGraph workflow graph.
"""

# LangGraph ships partial typing under strict mode.
# pyright: reportMissingTypeStubs=false
# pyright: reportUnknownMemberType=false

from __future__ import annotations

from typing import TYPE_CHECKING, Any, TypedDict

from langgraph.graph import END, START, StateGraph

if TYPE_CHECKING:
    from langgraph.checkpoint.base import BaseCheckpointSaver
    from langgraph.graph.state import CompiledStateGraph

    from cobalt.app.contracts.chat_model import ChatModel


class WorkflowState(TypedDict):
    """State passed between workflow graph nodes.

    Attributes:
        prompt: Prompt text sent to the model.
        response: Response.
    """

    prompt: str
    response: str


def build_workflow_graph(
    chat_model: ChatModel,
    checkpointer: BaseCheckpointSaver[Any] | None = None,
) -> CompiledStateGraph[WorkflowState, Any, WorkflowState, WorkflowState]:
    """Build the single-node workflow graph backed by ``chat_model``.

    Args:
        chat_model: Chat model implementation.
        checkpointer: Base checkpoint saver supplied by the caller.

    Returns:
        The single-node workflow graph backed by ``chat_model``.
    """

    async def respond(state: WorkflowState) -> dict[str, str]:
        """Complete the prompt with the chat model.

        Args:
            state: Workflow state supplied by the caller.

        Returns:
            The prompt with the chat model.
        """
        return {"response": await chat_model.complete(state["prompt"])}

    builder = StateGraph(WorkflowState)
    builder.add_node("respond", respond)
    builder.add_edge(START, "respond")
    builder.add_edge("respond", END)
    return builder.compile(checkpointer=checkpointer)
