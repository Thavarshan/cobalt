"""Configuration loading.

Every ``config/*.yaml`` file is loaded into a repository that supports
dot-notation access, mirroring Laravel's ``config()`` helper. The YAML
files remain the single source of truth.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any, cast

import yaml
from dotty_dictionary import Dotty  # type: ignore[attr-defined]

CONFIG_DIR = Path(__file__).resolve().parent


class Config:
    """Read-only configuration repository with dot-notation access."""

    def __init__(self, values: dict[str, Any]) -> None:
        """Wrap ``values`` in a dot-accessible structure."""
        self._values = Dotty(values)

    def get(self, key: str, default: Any = None) -> Any:
        """Return the value at ``key`` (for example ``"app.name"``)."""
        return self._values.get(key, default)

    def section(self, name: str) -> dict[str, Any]:
        """Return a whole top-level config section."""
        return cast("dict[str, Any]", dict(self._values.get(name, {})))


@lru_cache(maxsize=1)
def load_config() -> Config:
    """Load and merge every YAML file in the config directory."""
    values: dict[str, Any] = {}
    for path in sorted(CONFIG_DIR.glob("*.yaml")):
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        values[path.stem] = data
    return Config(values)


def config(key: str, default: Any = None) -> Any:
    """Return a configuration value using Laravel-style dot notation."""
    return load_config().get(key, default)
