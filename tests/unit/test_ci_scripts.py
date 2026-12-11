"""Unit tests for the repository CI guard scripts."""

from __future__ import annotations

import importlib.util
from pathlib import Path
from typing import TYPE_CHECKING, Any

import pytest

if TYPE_CHECKING:
    from types import ModuleType

_ROOT = Path(__file__).resolve().parents[2]


def _load(relative: str) -> ModuleType:
    """Load a CI script module from its repository path.

    Args:
        relative: Script path relative to the repository root.

    Returns:
        The loaded module.
    """
    path = _ROOT / relative
    spec = importlib.util.spec_from_file_location(
        path.stem,
        path,
    )
    if spec is None or spec.loader is None:
        message = f"cannot load {relative}"
        raise RuntimeError(message)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def licenses() -> ModuleType:
    """Provide the loaded license checker module.

    Returns:
        The ``check_licenses`` module.
    """
    return _load("scripts/ci/check_licenses.py")


@pytest.fixture(scope="module")
def workflows() -> ModuleType:
    """Provide the loaded workflow checker module.

    Returns:
        The ``check_workflows`` module.
    """
    return _load("scripts/ci/check_workflows.py")


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("MIT", True),
        ("Apache-2.0", True),
        ("BSD-3-Clause", True),
        ("LGPL-3.0-only", True),
        ("MPL-2.0", True),
        ("GPL-2.0-or-later", False),
        ("AGPL-3.0-only", False),
        ("GNU General Public License", False),
        ("", False),
    ],
)
def test_classify_license(
    licenses: ModuleType,
    text: str,
    expected: bool,
) -> None:
    """Classify permissive and strong-copyleft license strings.

    Args:
        licenses: Loaded license checker module.
        text: License string to classify.
        expected: Whether the policy accepts the license.
    """
    assert licenses.classify_license(text) is expected


def test_runtime_closure_follows_requirements(
    licenses: ModuleType,
) -> None:
    """Walk transitive runtime requirements from declared roots.

    Args:
        licenses: Loaded license checker module.
    """
    requires = {
        "app": ["framework", "db"],
        "framework": ["http"],
        "db": [],
        "http": [],
        "dev-tool": ["framework"],
    }
    closure = licenses.runtime_closure({"app"}, requires)
    assert closure == {"app", "framework", "db", "http"}


def _valid_workflow() -> dict[Any, Any]:
    """Build a minimal workflow document satisfying CI policy.

    Returns:
        A parsed workflow mapping expected to validate cleanly.
    """
    return {
        "permissions": {"contents": "read"},
        "concurrency": {
            "group": (
                "ci-${{ github.workflow }}-"
                "${{ github.event.pull_request.number || github.ref }}"
            ),
            "cancel-in-progress": (
                "${{ github.event_name == 'pull_request' }}"
            ),
        },
        True: {
            "push": {"branches": ["main"]},
            "pull_request": {"branches": ["main"]},
            "workflow_dispatch": None,
        },
        "jobs": {
            "lint": {
                "timeout-minutes": 10,
                "steps": [
                    {
                        "uses": (
                            "actions/checkout@"
                            "3d3c42e5aac5ba805825da76410c181273ba90b1"
                        ),
                    },
                ],
            },
            "ci-gate": {
                "timeout-minutes": 5,
                "needs": ["lint"],
                "if": "always()",
                "steps": [{"run": "true"}],
            },
        },
    }


def test_valid_workflow_passes(workflows: ModuleType) -> None:
    """Accept a minimal workflow that satisfies every policy.

    Args:
        workflows: Loaded workflow checker module.
    """
    assert workflows.validate_workflow(_valid_workflow()) == []


def test_unpinned_action_is_rejected(workflows: ModuleType) -> None:
    """Reject actions referenced by mutable version tag.

    Args:
        workflows: Loaded workflow checker module.
    """
    workflow = _valid_workflow()
    workflow["jobs"]["lint"]["steps"][0]["uses"] = "actions/checkout@v4"
    errors = workflows.validate_workflow(workflow)
    assert any("unpinned" in error for error in errors)


def test_incomplete_gate_is_rejected(workflows: ModuleType) -> None:
    """Reject a gate that does not need every other job.

    Args:
        workflows: Loaded workflow checker module.
    """
    workflow = _valid_workflow()
    workflow["jobs"]["ci-gate"]["needs"] = []
    errors = workflows.validate_workflow(workflow)
    assert any("must need every other job" in e for e in errors)


def test_missing_timeout_is_rejected(workflows: ModuleType) -> None:
    """Reject jobs without an explicit timeout.

    Args:
        workflows: Loaded workflow checker module.
    """
    workflow = _valid_workflow()
    del workflow["jobs"]["lint"]["timeout-minutes"]
    errors = workflows.validate_workflow(workflow)
    assert any("timeout-minutes" in error for error in errors)
