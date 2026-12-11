"""AI model catalog."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from cobalt.config import Config  # noqa: TC001 - Dishka reads it

if TYPE_CHECKING:
    from collections.abc import Mapping


@dataclass(frozen=True)
class ModelDefinition:
    """A model available to workflows."""

    id: str
    name: str
    provider: str


class ModelCatalog:
    """Read the model catalog from configuration."""

    def __init__(self, config: Config) -> None:
        """Store the configuration repository."""
        self._config = config

    @property
    def default(self) -> str | None:
        """Return the configured default model identifier."""
        default = self._config.get("models.default")
        return str(default) if default else None

    def all(self) -> list[ModelDefinition]:
        """Return every configured model."""
        entries: list[Mapping[str, Any]] = (
            self._config.get("models.catalog", []) or []
        )
        return [self._build(entry) for entry in entries]

    @staticmethod
    def _build(entry: Mapping[str, Any]) -> ModelDefinition:
        """Build a model definition, filling optional fields."""
        model_id = str(entry["id"])
        return ModelDefinition(
            id=model_id,
            name=str(entry.get("name", model_id)),
            provider=str(entry.get("provider", "unknown")),
        )
