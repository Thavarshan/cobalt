# Contributing

Thank you for contributing.

## Development setup

Install uv, clone the repository, and run:

    uv sync --group dev
    make hooks

## Quality checks

Before submitting a pull request, run:

    make check

`make check` runs every mandatory gate: Ruff lint and format,
multiline docstring and documentation coverage checks, strict
Pyright and Mypy, Import Linter architecture contracts, Xenon
complexity, Vulture dead code, Pylint duplicate-code, Deptry
dependency hygiene, the full test suite at 95% branch coverage,
and a package build. Run `make security` for Bandit, pip-audit,
and secret scanning, `make fix` for safe automatic fixes, and
`make ci` for the complete CI-equivalent gate.

Production docstrings must span multiple lines in Google style
with accurately documented arguments and return values. Keep
comments explanatory: they should say why, not what.

## Pull requests

- Keep changes focused.
- Add tests for new behaviour.
- Update documentation when required.
- Explain the reason for your changes.
