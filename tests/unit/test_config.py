"""Tests for the configuration repository."""

from cobalt.config import Config, config, load_config


def test_config_get_supports_dot_notation() -> None:
    """Read nested values with Laravel-style dot notation."""
    settings = Config({"app": {"name": "Cobalt"}})

    assert settings.get("app.name") == "Cobalt"
    assert settings.get("app.missing", "fallback") == "fallback"


def test_config_section_returns_mapping() -> None:
    """Return a whole section as a plain mapping."""
    settings = Config({"database": {"default": "postgres"}})

    assert settings.section("database") == {"default": "postgres"}
    assert settings.section("missing") == {}


def test_load_config_reads_yaml_files() -> None:
    """Load every YAML file into the repository."""
    load_config.cache_clear()

    settings = load_config()

    assert settings.get("app.name") == "Cobalt"
    assert settings.get("auth.default") == "api"
    assert config("app.env") == "local"
