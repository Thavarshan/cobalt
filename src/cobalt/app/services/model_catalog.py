"""AI model catalog.

This module implements the aI model catalog.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from cobalt.config import Config  # noqa: TC001 - Dishka reads it

if TYPE_CHECKING:
    from collections.abc import Mapping


@dataclass(frozen=True)
class ModelDefinition:
    """A model available to workflows.

    Attributes:
        id: Id.
        name: Name of the record.
        provider: Service provider instance.
    """

    id: str
    name: str
    provider: str


class ModelCatalog:
    """Read the model catalog from configuration.

    Attributes:
        _config: Application configuration.
    """

    def __init__(self, config: Config) -> None:
        """Store the configuration repository.

        Args:
            config: Application configuration.
        """
        self._config = config

    @property
    def default(self) -> str | None:
        """Return the configured default model identifier.

        Returns:
            The configured default model identifier.
        """
        return self._config.get_str("models.default") or None

    def all(self) -> list[ModelDefinition]:
        """Return every configured model.

        Returns:
            Every configured model.
        """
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
