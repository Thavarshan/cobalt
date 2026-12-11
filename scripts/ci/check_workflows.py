"""Validate the structure and policy of the CI workflow.

No third-party workflow validator is pinned in this repository,
so this checker enforces the parts of the policy that matter
for a trustworthy gate: least-privilege permissions, explicit
timeouts, immutable action pins, no failure concealment, and
a ``ci-gate`` job that depends on every other job so nothing
mandatory can be silently skipped when jobs are added.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import Any

import yaml

__all__ = ["main", "validate_workflow"]

_PINNED = re.compile(r"@[0-9a-f]{40}$")


def _needs(job: dict[str, Any]) -> set[str]:
    """Return the normalized ``needs`` entries of a job.

    Args:
        job: Parsed job mapping from the workflow.

    Returns:
        The set of job identifiers the job depends on.
    """
    needs = job.get("needs", [])
    if isinstance(needs, str):
        return {needs}
    return set(needs)


def _triggers(data: dict[Any, Any]) -> dict[Any, Any]:
    """Return the parsed ``on`` section of a workflow.

    Args:
        data: Parsed workflow document. YAML 1.1 parsers read
            the bare key ``on`` as the boolean ``True``.

    Returns:
        The trigger mapping, or an empty mapping when absent.
    """
    section = data.get(True, data.get("on", {}))
    return section if isinstance(section, dict) else {}


def _branches(section: dict[Any, Any], event: str) -> list[Any]:
    """Return the branch filter declared for one trigger event.

    Args:
        section: Trigger mapping of the workflow.
        event: Event name, such as ``push`` or ``pull_request``.

    Returns:
        The configured branch names for the event.
    """
    config = section.get(event, {})
    if not isinstance(config, dict):
        return []
    return list(config.get("branches", []))


def _check_header(data: dict[Any, Any]) -> list[str]:
    """Check permissions, concurrency, and trigger policy.

    Args:
        data: Parsed workflow document.

    Returns:
        Violations found in the workflow header.
    """
    errors: list[str] = []
    if data.get("permissions") != {"contents": "read"}:
        errors.append("top-level permissions must be contents: read")
    concurrency = data.get("concurrency", {})
    group = str(concurrency.get("group", ""))
    if "github.workflow" not in group:
        errors.append("concurrency group must be keyed by workflow")
    cancel = str(concurrency.get("cancel-in-progress", ""))
    if "pull_request" not in cancel:
        errors.append("concurrency must cancel superseded PR runs")
    triggers = _triggers(data)
    errors.extend(
        f"{event} trigger must target main"
        for event in ("push", "pull_request")
        if "main" not in _branches(triggers, event)
    )
    if "workflow_dispatch" not in triggers:
        errors.append("workflow_dispatch trigger is required")
    return errors


def _check_job(name: str, job: Any) -> list[str]:
    """Check one job against timeout and pinning policy.

    Args:
        name: Job identifier used in diagnostics.
        job: Parsed job mapping, or any parsed value.

    Returns:
        Violations found in the job definition.
    """
    if not isinstance(job, dict):
        return [f"job {name} must be a mapping"]
    errors: list[str] = []
    timeout = job.get("timeout-minutes")
    if not isinstance(timeout, int) or timeout < 1:
        errors.append(f"job {name} must set timeout-minutes")
    if job.get("continue-on-error") is True:
        errors.append(f"job {name} must not continue on error")
    for step in job.get("steps", []):
        if isinstance(step, dict):
            errors.extend(_check_step(name, step))
    return errors


def _check_step(name: str, step: dict[str, Any]) -> list[str]:
    """Check one step for failure concealment and pinning.

    Args:
        name: Job identifier used in diagnostics.
        step: Parsed step mapping.

    Returns:
        Violations found in the step definition.
    """
    errors: list[str] = []
    if step.get("continue-on-error") is True:
        errors.append(f"job {name} step must not hide failures")
    uses = str(step.get("uses", ""))
    if uses and not uses.startswith("./") and _PINNED.search(uses) is None:
        errors.append(f"job {name} action unpinned: {uses}")
    return errors


def _check_gate(jobs: dict[str, Any]) -> list[str]:
    """Check the final gate depends on every other job.

    Args:
        jobs: Mapping of job identifiers to parsed jobs.

    Returns:
        Violations found in the gate definition.
    """
    gate = jobs.get("ci-gate")
    if not isinstance(gate, dict):
        return ["ci-gate job is required"]
    errors: list[str] = []
    if _needs(gate) != set(jobs) - {"ci-gate"}:
        errors.append("ci-gate must need every other job")
    if "always()" not in str(gate.get("if", "")):
        errors.append("ci-gate must run with if: always()")
    return errors


def validate_workflow(data: dict[Any, Any]) -> list[str]:
    """Check one parsed workflow document against CI policy.

    Args:
        data: Parsed workflow YAML document.

    Returns:
        Human-readable policy violations, empty when compliant.
    """
    jobs: dict[str, Any] = data.get("jobs", {})
    errors = _check_header(data)
    for name, job in jobs.items():
        errors.extend(_check_job(name, job))
    errors.extend(_check_gate(jobs))
    return errors


def main() -> int:
    """Validate the repository workflow and return a status code.

    Returns:
        Zero when the workflow satisfies the policy, else one.
    """
    root = Path(__file__).resolve().parents[2]
    path = root / ".github" / "workflows" / "ci.yml"
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    errors = validate_workflow(data)
    if errors:
        for error in errors:
            sys.stderr.write(f"ERROR: {error}\n")
        return 1
    sys.stdout.write("CI workflow policy passed.\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
