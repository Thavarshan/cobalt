"""Workflow runner contract.

This module implements the workflow runner contract.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from uuid import UUID


@runtime_checkable
class WorkflowRunner(Protocol):
    """Run AI workflows and persist their outcomes.

    Implementations of this protocol provide these operations.
    """

    async def run(
        self,
        *,
        prompt: str,
        model: str | None = None,
        run_id: UUID,
    ) -> str:
        """Run the workflow for ``prompt`` and return its response.

        Args:
            prompt: Prompt text sent to the model.
            model: Model name.
            run_id: Identifier of the workflow run.

        Returns:
            The workflow for ``prompt`` and return its response.
        """
        ...
