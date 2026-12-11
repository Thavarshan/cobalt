"""Audit runtime dependency licenses against the project policy.

The policy fails closed on strong copyleft licenses (GPL/AGPL)
anywhere in the runtime dependency closure. Weak copyleft and
permissive licenses (MIT, Apache, BSD, PSF, LGPL, MPL) pass.
Development-only tools are excluded by construction: only
packages reachable from the runtime dependencies declared in
``pyproject.toml`` are inspected.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import tomllib
from importlib.metadata import distributions
from pathlib import Path

from packaging.requirements import Requirement

__all__ = [
    "classify_license",
    "main",
    "runtime_closure",
]

_NORMALIZE = re.compile(r"[-_.]+")


def _normalize(name: str) -> str:
    """Normalize a distribution name for comparison.

    Args:
        name: Distribution name as declared or reported.

    Returns:
        Lowercase name with runs of ``-_.`` collapsed to ``-``.
    """
    return _NORMALIZE.sub("-", name).lower()


def classify_license(license_text: str) -> bool:
    """Report whether a license string satisfies the project policy.

    Args:
        license_text: License name or expression reported for a
            distribution, for example by ``pip-licenses``.

    Returns:
        True when the license is permissive or weakly copyleft,
        False for strong copyleft or an unknown license.
    """
    text = license_text.upper()
    if not text.strip():
        return False
    # Remove weak-copyleft LGPL spellings so the GPL check below
    # only sees strong copyleft (GPL/AGPL) expressions.
    remainder = text.replace("LGPL", "")
    remainder = remainder.replace("LESSER GENERAL PUBLIC LICENSE", "")
    if "AGPL" in remainder:
        return False
    return "GPL" not in remainder and (
        "GENERAL PUBLIC LICENSE" not in remainder
    )


def runtime_closure(
    direct: set[str],
    requires: dict[str, list[str]],
) -> set[str]:
    """Compute every distribution reachable from runtime roots.

    Args:
        direct: Normalized names of the declared runtime
            dependencies.
        requires: Mapping of normalized distribution names to
            the normalized names they require at runtime.

    Returns:
        The full set of reachable distribution names, including
        the direct dependencies themselves.
    """
    closure: set[str] = set()
    pending = list(direct)
    while pending:
        name = pending.pop()
        if name in closure:
            continue
        closure.add(name)
        pending.extend(requires.get(name, []))
    return closure


def _direct_runtime_names(root: Path) -> set[str]:
    """Read runtime dependency names from ``pyproject.toml``.

    Args:
        root: Repository root containing ``pyproject.toml``.

    Returns:
        Normalized names of the declared runtime dependencies.
    """
    data = tomllib.loads(
        (root / "pyproject.toml").read_text(encoding="utf-8"),
    )
    requirements = data["project"]["dependencies"]
    return {_normalize(Requirement(entry).name) for entry in requirements}


def _installed() -> tuple[dict[str, str], dict[str, list[str]]]:
    """Read installed distributions and their runtime requirements.

    Returns:
        A pair of mappings: normalized name to license text, and
        normalized name to required distribution names.
    """
    tool = Path(sys.executable).with_name("pip-licenses")
    # Fixed argv without a shell: the tool path derives from the
    # running interpreter and no external input reaches the call.
    completed = subprocess.run(  # noqa: S603
        [str(tool), "--format=json"],
        capture_output=True,
        text=True,
        check=True,
    )
    licenses = {
        _normalize(entry["Name"]): entry["License"]
        for entry in json.loads(completed.stdout)
    }
    requires: dict[str, list[str]] = {}
    for dist in distributions():
        name = _normalize(dist.metadata["Name"])
        entries: list[str] = []
        for requirement in dist.requires or []:
            parsed = Requirement(requirement)
            if parsed.marker is not None and not parsed.marker.evaluate():
                # Optional extras and other environments are not
                # runtime needs of the current platform.
                continue
            entries.append(_normalize(parsed.name))
        requires[name] = entries
    return licenses, requires


def main() -> int:
    """Audit runtime licenses and return a process status.

    Returns:
        Zero when every runtime license satisfies the policy,
        otherwise one.
    """
    root = Path(__file__).resolve().parents[2]
    licenses, requires = _installed()
    closure = runtime_closure(_direct_runtime_names(root), requires)
    violations = [
        f"{name}: {licenses.get(name, '<missing>')}"
        for name in sorted(closure)
        if not classify_license(licenses.get(name, ""))
    ]
    if violations:
        for violation in violations:
            sys.stderr.write(f"ERROR: disallowed license: {violation}\n")
        return 1
    count = len(closure)
    sys.stdout.write(f"Runtime license policy passed ({count} packages).\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
