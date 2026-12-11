"""Resolve service dependencies for job handlers.

This module implements the resolve service dependencies for job handlers.
"""

from __future__ import annotations

import inspect
from typing import TYPE_CHECKING, Any, get_type_hints

from cobalt.app.exceptions.invalid_job_error import InvalidJobError

if TYPE_CHECKING:
    from dishka import AsyncContainer

    from cobalt.app.jobs.job import Job


class JobResolver:
    """Resolve the services declared by a job's ``handle`` signature.

    Attributes:
        _container: Dishka container.
    """

    def __init__(self, container: AsyncContainer) -> None:
        """Store the request-scoped container.

        Args:
            container: Dishka container.
        """
        self._container = container

    async def dependencies(self, job: Job) -> dict[str, Any]:
        """Return the services required by ``job``.

        Args:
            job: Job class or instance to resolve.

        Returns:
            The services required by ``job``.
        """
        handler = type(job).handle
        signature = inspect.signature(handler)
        hints = get_type_hints(handler)
        dependencies: dict[str, Any] = {}

        for name, parameter in signature.parameters.items():
            if name == "self":
                continue
            if parameter.default is not inspect.Parameter.empty:
                continue
            dependency = hints.get(name)
            if dependency is None:
                message = f"{type(job).path()}:{name}"
                raise InvalidJobError(message)
            dependencies[name] = await self._container.get(dependency)

        return dependencies
