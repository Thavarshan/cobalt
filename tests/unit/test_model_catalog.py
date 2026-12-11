"""Tests for the model catalog."""

from cobalt.app.services.model_catalog import (
    ModelCatalog,
    ModelDefinition,
)
from cobalt.config import Config


def test_model_catalog_reads_configured_models() -> None:
    """Return the default model and every configured entry."""
    catalog = ModelCatalog(
        Config(
            {
                "models": {
                    "default": "gpt-4o-mini",
                    "catalog": [
                        {
                            "id": "gpt-4o-mini",
                            "name": "GPT-4o mini",
                            "provider": "openai",
                        },
                    ],
                },
            },
        ),
    )

    assert catalog.default == "gpt-4o-mini"
    assert catalog.all() == [
        ModelDefinition(
            id="gpt-4o-mini",
            name="GPT-4o mini",
            provider="openai",
        ),
    ]


def test_model_catalog_fills_optional_fields() -> None:
    """Fall back to the identifier and an unknown provider."""
    catalog = ModelCatalog(
        Config({"models": {"catalog": [{"id": "custom-model"}]}}),
    )

    assert catalog.default is None
    assert catalog.all() == [
        ModelDefinition(
            id="custom-model",
            name="custom-model",
            provider="unknown",
        ),
    ]


def test_model_catalog_handles_missing_configuration() -> None:
    """Return no models when the catalog is not configured."""
    catalog = ModelCatalog(Config({}))

    assert catalog.default is None
    assert catalog.all() == []
