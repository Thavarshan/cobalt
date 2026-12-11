"""Unit tests for the Python source standards checker."""

from __future__ import annotations

import importlib.util
from pathlib import Path
from typing import TYPE_CHECKING

import pytest

if TYPE_CHECKING:
    from types import ModuleType

_SCRIPT = (
    Path(__file__).resolve().parents[2]
    / "scripts"
    / "check_python_standards.py"
)


def _load() -> ModuleType:
    """Load the standards checker module from its script path."""
    spec = importlib.util.spec_from_file_location(
        "check_python_standards",
        _SCRIPT,
    )
    if spec is None or spec.loader is None:
        message = "cannot load check_python_standards.py"
        raise RuntimeError(message)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def standards() -> ModuleType:
    """Provide the loaded standards checker module."""
    return _load()


def _write(tmp_path: Path, source: str, relative: str) -> Path:
    """Write ``source`` under ``tmp_path/relative`` and return it."""
    path = tmp_path / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(source, encoding="utf-8")
    return path


def test_rejects_one_line_docstrings(
    standards: ModuleType,
    tmp_path: Path,
) -> None:
    """Flag a public function whose docstring occupies one line."""
    path = _write(
        tmp_path,
        'def greet() -> str:\n    """Return a greeting."""\n    return "hi"\n',
        "src/example.py",
    )
    errors = standards.validate_python_file(path)
    assert any("must span multiple lines" in e for e in errors)


def test_accepts_multiline_docstrings(
    standards: ModuleType,
    tmp_path: Path,
) -> None:
    """Accept a public function with a multiline docstring."""
    path = _write(
        tmp_path,
        '"""Example module.\n\nThis module implements the example.\n"""\n'
        'def greet() -> str:\n    """Return a greeting.\n\n'
        '    Returns:\n        The greeting text.\n    """\n'
        '    return "hi"\n',
        "src/example.py",
    )
    assert standards.validate_python_file(path) == []


def test_rejects_missing_docstrings(
    standards: ModuleType,
    tmp_path: Path,
) -> None:
    """Flag a public class with no docstring at all."""
    path = _write(
        tmp_path,
        "class Greeter:\n    pass\n",
        "src/example.py",
    )
    errors = standards.validate_python_file(path)
    assert any("missing docstring" in e for e in errors)


def test_exempts_private_helpers(
    standards: ModuleType,
    tmp_path: Path,
) -> None:
    """Allow one-line docstrings on private helper functions."""
    path = _write(
        tmp_path,
        '"""Example module.\n\nThis module implements the example.\n"""\n'
        'def _helper() -> str:\n    """Return a value."""\n    return "x"\n',
        "src/example.py",
    )
    assert standards.validate_python_file(path) == []


def test_rejects_long_lines(
    standards: ModuleType,
    tmp_path: Path,
) -> None:
    """Flag physical lines longer than the 80-column limit."""
    path = _write(
        tmp_path,
        "# " + "x" * 90 + "\nvalue = 1\n",
        "src/example.py",
    )
    errors = standards.validate_python_file(path)
    assert any("line exceeds" in e for e in errors)


def test_exempts_directive_lines(
    standards: ModuleType,
    tmp_path: Path,
) -> None:
    """Allow long lines carrying a lint suppression directive."""
    path = _write(
        tmp_path,
        "value = 1  # noqa: F401 - " + "x" * 80 + "\n",
        "src/example.py",
    )
    errors = standards.validate_python_file(path)
    assert not any("line exceeds" in e for e in errors)


def test_rejects_invalid_syntax(
    standards: ModuleType,
    tmp_path: Path,
) -> None:
    """Report syntax errors instead of raising them."""
    path = _write(tmp_path, "def broken(:\n", "src/example.py")
    errors = standards.validate_python_file(path)
    assert any("invalid Python syntax" in e for e in errors)


def test_requires_configured_line_length(
    standards: ModuleType,
    tmp_path: Path,
) -> None:
    """Fail closed when pyproject sets a different line length."""
    (tmp_path / "pyproject.toml").write_text(
        "[tool.ruff]\nline-length = 100\n",
        encoding="utf-8",
    )
    with pytest.raises(standards.PythonStandardsConfigurationError):
        standards.validate_repository(tmp_path)
