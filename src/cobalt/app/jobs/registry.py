"""Resolve queued job classes by their stored names.

This module implements the resolve queued job classes by their stored names.
"""

from importlib import import_module
from typing import Any

from cobalt.app.exceptions.invalid_job_error import InvalidJobError
from cobalt.app.jobs.job import Job


def resolve_job(path: str) -> type[Job]:
    """Return the job class named by ``path``.

    Args:
        path: Path to resolve.

    Returns:
        The job class named by ``path``.
    """
    module_name, separator, qualname = path.partition(":")
    if not separator or not module_name or not qualname:
        raise InvalidJobError(path)

    target: Any = import_module(module_name)
    for part in qualname.split("."):
        target = getattr(target, part, None)
        if target is None:
            raise InvalidJobError(path)

    if not isinstance(target, type) or not issubclass(target, Job):
        raise InvalidJobError(path)
    return target
