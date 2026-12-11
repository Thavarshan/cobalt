"""Workflow run repository contract.

This module implements the workflow run repository contract.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from uuid import UUID

    from cobalt.app.models.workflow_run import WorkflowRunRecord


@runtime_checkable
class WorkflowRunRepository(Protocol):
    """Persistence operations for workflow runs.

    Implementations of this protocol provide these operations.
    """

    async def find(self, identifier: UUID) -> WorkflowRunRecord | None:
        """Return the run with ``identifier`` or ``None``.

        Args:
            identifier: Identifier to look up.

        Returns:
            The run with ``identifier`` or ``None``.
        """
        ...

    async def add(self, instance: WorkflowRunRecord) -> WorkflowRunRecord:
        """Persist and return ``instance``.

        Args:
            instance: Model instance to persist.

        Returns:
            And return ``instance``.
        """
        ...

    async def save(self, instance: WorkflowRunRecord) -> WorkflowRunRecord:
        """Flush changes to ``instance`` and return it.

        Args:
            instance: Model instance to persist.

        Returns:
            Changes to ``instance`` and return it.
        """
        ...
