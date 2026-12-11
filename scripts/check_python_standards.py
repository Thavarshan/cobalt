"""Enforce source standards that Ruff cannot express.

Ruff already enforces the 80-column limit and Google docstring
layout. This checker adds the rules that need whole-file context:

* every public module, class, and function in ``src`` carries a
  docstring spanning multiple lines;
* maintained Python files parse and use LF line endings.

Private helpers and dunder methods other than ``__init__`` are
exempt from the multiline rule because their one-line docstrings
already live next to the implementation they describe.
"""

from __future__ import annotations

import argparse
import ast
import re
import sys
import tomllib
from pathlib import Path

REQUIRED_LINE_LENGTH = 80
SOURCE_DIRECTORIES = ("src", "tests", "scripts")
# Machine-readable directives are governed by Ruff's E501 handling,
# which exempts them, so the physical check skips those lines too.
_DIRECTIVE = re.compile(r"#\s*(noqa|type:\s*ignore|pyright:\s*ignore)")

__all__ = [
    "PythonStandardsConfigurationError",
    "main",
    "validate_python_file",
    "validate_repository",
]


class PythonStandardsConfigurationError(Exception):
    """Describe invalid project configuration for the source checker.

    The exception centralizes the diagnostic format so validation
    sites can provide a path and reason without constructing
    inconsistent messages.

    Args:
        path: Project configuration file that could not be read.
        reason: Concise diagnostic explaining the invalid value.
    """

    def __init__(self, path: Path, reason: str) -> None:
        """Store the affected configuration path and reason.

        Args:
            path: Project configuration file that could not be read.
            reason: Concise diagnostic explaining the invalid value.
        """
        message = f"{path}: {reason}"
        super().__init__(message)


def _line_length(root: Path) -> int:
    """Read Ruff's line length so the policy has one source of truth.

    Args:
        root: Repository root containing ``pyproject.toml``.

    Returns:
        The configured line-length limit, which must be 80.

    Raises:
        PythonStandardsConfigurationError: If the configuration is
            missing, malformed, or does not set the limit to 80.
    """
    path = root / "pyproject.toml"
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as exc:
        reason = f"cannot read project configuration: {exc}"
        raise PythonStandardsConfigurationError(path, reason) from exc
    tool = data.get("tool", {})
    ruff = tool.get("ruff", {}) if isinstance(tool, dict) else {}
    limit = ruff.get("line-length") if isinstance(ruff, dict) else None
    if limit != REQUIRED_LINE_LENGTH:
        reason = f"tool.ruff.line-length must remain {REQUIRED_LINE_LENGTH}"
        raise PythonStandardsConfigurationError(path, reason)
    return REQUIRED_LINE_LENGTH


def _docstring(
    body: list[ast.stmt],
) -> ast.Expr | None:
    """Return the literal expression used as a docstring, if any.

    Args:
        body: Statements belonging to a module, class, or function.

    Returns:
        The docstring expression, or ``None`` when absent.
    """
    if not body or not isinstance(body[0], ast.Expr):
        return None
    value = body[0].value
    if not isinstance(value, ast.Constant):
        return None
    return body[0] if isinstance(value.value, str) else None


def _is_private(name: str) -> bool:
    """Report whether a callable is exempt from the multiline rule.

    Args:
        name: Function or method name to classify.

    Returns:
        True for private helpers and dunder methods other than
        ``__init__``, whose contracts are not part of the public
        API documented for consumers.
    """
    if name.startswith("__") and name.endswith("__"):
        return name != "__init__"
    return name.startswith("_")


def _is_overload(node: ast.FunctionDef | ast.AsyncFunctionDef) -> bool:
    """Report whether a function is an overload declaration.

    Args:
        node: Function definition to inspect.

    Returns:
        True when decorated with ``overload``, because overloads
        document through their implementation signature instead.
    """
    for decorator in node.decorator_list:
        target = decorator
        if isinstance(target, ast.Call):
            target = target.func
        if isinstance(target, ast.Name) and target.id == "overload":
            return True
        if isinstance(target, ast.Attribute):
            return target.attr == "overload"
    return False


def _docblock_errors(
    path: Path,
    tree: ast.Module,
) -> list[str]:
    """Check multiline docstrings for public production declarations.

    Args:
        path: Source file being validated, used in diagnostics.
        tree: Parsed module syntax tree.

    Returns:
        Human-readable violations, one per offending declaration.
    """
    errors: list[str] = []
    declarations: list[tuple[str, ast.AST]] = [("module", tree)]
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            declarations.append((f"class {node.name}", node))
        elif isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
            if _is_private(node.name) or _is_overload(node):
                continue
            declarations.append((f"function {node.name}", node))
    for description, node in declarations:
        body: list[ast.stmt] = getattr(node, "body", [])
        expression = _docstring(body)
        line = 1 if isinstance(node, ast.Module) else node.lineno
        if expression is None:
            errors.append(
                f"{path}:{line}: {description} missing docstring",
            )
        elif expression.end_lineno is None or (
            expression.end_lineno <= expression.lineno
        ):
            errors.append(
                f"{path}:{line}: {description} docstring must "
                "span multiple lines",
            )
    return errors


def validate_python_file(
    path: Path,
    *,
    max_line_length: int = REQUIRED_LINE_LENGTH,
    check_line_length: bool = True,
    check_docstrings: bool = True,
    check_syntax: bool = True,
) -> list[str]:
    """Validate one Python file against the enabled source standards.

    Args:
        path: Python source file to inspect.
        max_line_length: Maximum number of characters per line.
        check_line_length: Whether to enforce the physical line cap.
        check_docstrings: Whether to enforce multiline docstrings.
        check_syntax: Whether the source must parse as Python.

    Returns:
        Human-readable violations for the enabled checks.
    """
    try:
        source = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        return [f"{path}: cannot read UTF-8 source: {exc}"]
    errors: list[str] = []
    if check_line_length:
        errors.extend(
            f"{path}:{number}: line exceeds {max_line_length} "
            f"characters ({len(line)})"
            for number, line in enumerate(source.splitlines(), start=1)
            if len(line) > max_line_length and _DIRECTIVE.search(line) is None
        )
    if "\r" in source:
        errors.append(f"{path}: line endings must be LF")
    if not check_docstrings and not check_syntax:
        return errors
    try:
        tree = ast.parse(source, filename=str(path))
    except SyntaxError as exc:
        errors.append(
            f"{path}:{exc.lineno}: invalid Python syntax: {exc.msg}",
        )
        return errors
    if check_docstrings and "src" in path.parts:
        errors.extend(_docblock_errors(path, tree))
    return errors


def _python_files(root: Path) -> list[Path]:
    """List maintained Python files below the repository root.

    Args:
        root: Repository root containing the source directories.

    Returns:
        Sorted Python files, excluding generated cache directories.
    """
    files = [
        path
        for directory in SOURCE_DIRECTORIES
        for path in (root / directory).rglob("*.py")
        if path.is_file() and "__pycache__" not in path.parts
    ]
    return sorted(files)


def validate_repository(
    root: Path,
    *,
    check_line_length: bool = True,
    check_docstrings: bool = True,
    check_syntax: bool = True,
) -> list[str]:
    """Check every maintained Python file under the repository root.

    Args:
        root: Repository root containing ``pyproject.toml``.
        check_line_length: Whether to enforce the physical line cap.
        check_docstrings: Whether to enforce multiline docstrings.
        check_syntax: Whether maintained sources must parse.

    Returns:
        Violations from all discovered Python files.
    """
    limit = _line_length(root)
    return [
        error
        for path in _python_files(root)
        for error in validate_python_file(
            path,
            max_line_length=limit,
            check_line_length=check_line_length,
            check_docstrings=check_docstrings,
            check_syntax=check_syntax,
        )
    ]


def main() -> int:
    """Run the repository source checks and return a process status.

    Returns:
        Zero when every enabled check passes, otherwise one.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parents[1],
        help="repository root to validate",
    )
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument(
        "--docblocks-only",
        action="store_true",
        help="check multiline documentation and syntax in src",
    )
    modes.add_argument(
        "--line-length-only",
        action="store_true",
        help="check the physical line-length cap and LF endings",
    )
    modes.add_argument(
        "--syntax-only",
        action="store_true",
        help="parse maintained Python files without importing them",
    )
    args = parser.parse_args()
    try:
        errors = validate_repository(
            args.root,
            check_line_length=(
                not args.docblocks_only and not args.syntax_only
            ),
            check_docstrings=(
                not args.line_length_only and not args.syntax_only
            ),
            check_syntax=not args.line_length_only,
        )
    except PythonStandardsConfigurationError as exc:
        sys.stderr.write(f"ERROR: {exc}\n")
        return 1
    if errors:
        for error in errors:
            sys.stderr.write(f"ERROR: {error}\n")
        return 1
    sys.stdout.write("Python source standards passed.\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
