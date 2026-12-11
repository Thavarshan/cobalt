"""Configuration loading.

Every ``config/*.yaml`` file is loaded into a repository that supports
dot-notation access. The YAML files remain the single source of truth, while
environment variables can override values through ``${VAR}`` and
``${VAR:-default}`` placeholders. A local ``.env`` file is loaded first.
"""

from __future__ import annotations

import os
import re
from functools import lru_cache
from pathlib import Path
from typing import TYPE_CHECKING, Any, cast

import yaml
from dotenv import load_dotenv
from dotty_dictionary import Dotty  # type: ignore[attr-defined]

CONFIG_DIR = Path(__file__).resolve().parent

if TYPE_CHECKING:
    from collections.abc import Iterable
PROJECT_ROOT = CONFIG_DIR.parents[2]
ENV_FILE = PROJECT_ROOT / ".env"
ENV_PATTERN = re.compile(
    r"\$\{(?P<name>[A-Za-z_][A-Za-z0-9_]*)(?::-(?P<default>[^}]*))?\}",
)


class Config:
    """Read-only configuration repository with dot-notation access.

    Attributes:
        values: Mapping of configuration values.
    """

    def __init__(self, values: dict[str, Any]) -> None:
        """Wrap ``values`` in a dot-accessible structure.

        Args:
            values: Mapping of configuration values.
        """
        self._values = Dotty(values)

    def get(self, key: str, default: Any = None) -> Any:
        """Return the value at ``key`` (for example ``"app.name"``).

        Args:
            key: Lookup key.
            default: Value used when no value is supplied.

        Returns:
            The value at ``key`` (for example ``"app.name"``).
        """
        return self._values.get(key, default)

    def get_str(self, key: str, default: str = "") -> str:
        """Return the value at ``key`` as a string.

        Args:
            key: Lookup key.
            default: Value used when no value is supplied.

        Returns:
            The value at ``key`` as a string.
        """
        return str(self.get(key, default))

    def get_int(self, key: str, default: int = 0) -> int:
        """Return the value at ``key`` as an integer.

        Args:
            key: Lookup key.
            default: Value used when no value is supplied.

        Returns:
            The value at ``key`` as an integer.
        """
        return int(self.get(key, default))

    def get_float(self, key: str, default: float = 0.0) -> float:
        """Return the value at ``key`` as a float.

        Args:
            key: Lookup key.
            default: Value used when no value is supplied.

        Returns:
            The value at ``key`` as a float.
        """
        return float(self.get(key, default))

    def get_bool(self, key: str, default: bool = False) -> bool:
        """Return the value at ``key`` as a boolean.

        Args:
            key: Lookup key.
            default: Value used when no value is supplied.

        Returns:
            The value at ``key`` as a boolean.
        """
        value = self.get(key, default)
        return value if isinstance(value, bool) else bool(value)

    def section(self, name: str) -> dict[str, Any]:
        """Return the mapping at ``name`` using dot notation.

        Args:
            name: Name of the record.

        Returns:
            The mapping at ``name`` using dot notation.
        """
        values: Any = self._values.get(name, {})
        return cast("dict[str, Any]", dict(values))


@lru_cache(maxsize=1)
def load_config() -> Config:
    """Load the environment and every YAML file in the config directory.

    Returns:
        The environment and every YAML file in the config directory.
    """
    load_dotenv(ENV_FILE, override=False)

    values: dict[str, Any] = {}
    for path in sorted(CONFIG_DIR.glob("*.yaml")):
        loaded: Any = yaml.safe_load(path.read_text(encoding="utf-8"))
        data = cast("dict[str, Any]", loaded or {})
        values[path.stem] = _resolve(data)
    return Config(values)


def config(key: str, default: Any = None) -> Any:
    """Return a configuration value using dot notation.

    Args:
        key: Lookup key.
        default: Value used when no value is supplied.

    Returns:
        A configuration value using dot notation.
    """
    return load_config().get(key, default)


def _resolve(value: Any) -> Any:
    """Recursively resolve environment placeholders in ``value``."""
    if isinstance(value, dict):
        mapping = cast("dict[str, Any]", value)
        return {key: _resolve(item) for key, item in mapping.items()}
    if isinstance(value, list):
        return [_resolve(item) for item in cast("Iterable[Any]", value)]
    if not isinstance(value, str) or "${" not in value:
        return value

    match = ENV_PATTERN.fullmatch(value)
    if match is not None:
        raw = os.getenv(match.group("name"), match.group("default") or "")
        return _coerce(raw)

    return ENV_PATTERN.sub(_env_value, value)


def _env_value(match: re.Match[str]) -> str:
    """Return the environment value for a placeholder ``match``."""
    return os.getenv(match.group("name"), match.group("default") or "")


def _coerce(raw: str) -> Any:
    """Convert an environment value to the closest YAML scalar."""
    if raw == "":
        return ""
    lowered = raw.lower()
    if lowered == "true":
        return True
    if lowered == "false":
        return False
    if lowered in {"null", "none"}:
        return None
    try:
        return int(raw)
    except ValueError:
        pass
    try:
        return float(raw)
    except ValueError:
        return raw
