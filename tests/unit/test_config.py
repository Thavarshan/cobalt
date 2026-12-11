"""Tests for the configuration repository."""

# White-box tests exercise the config resolver internals directly.
# pyright: reportPrivateUsage=false

import os
from pathlib import Path

import pytest

from cobalt.config import Config, _resolve, config, load_config


def test_config_get_supports_dot_notation() -> None:
    """Read nested values with dot notation."""
    settings = Config({"app": {"name": "Cobalt"}})

    assert settings.get("app.name") == "Cobalt"
    assert settings.get("app.missing", "fallback") == "fallback"


def test_config_typed_getters() -> None:
    """Return typed values and defaults from the typed getters."""
    settings = Config(
        {
            "values": {
                "text": "text",
                "count": "42",
                "ratio": "1.5",
                "flag": True,
                "number": 7,
            },
        },
    )

    assert settings.get_str("values.text") == "text"
    assert settings.get_str("values.missing", "fallback") == "fallback"
    assert settings.get_int("values.count") == 42
    assert settings.get_int("values.missing", 3) == 3
    assert settings.get_float("values.ratio") == 1.5
    assert settings.get_float("values.missing", 0.5) == 0.5
    assert settings.get_bool("values.flag") is True
    assert settings.get_bool("values.missing", default=True) is True
    assert settings.get_bool("values.number") is True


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


def test_load_config_loads_dotenv_file(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Load a local ``.env`` file before the YAML configuration."""
    env_file = tmp_path / ".env"
    env_file.write_text("COBALT_DOTENV_TEST=loaded\n", encoding="utf-8")
    monkeypatch.setattr("cobalt.config.ENV_FILE", env_file)
    monkeypatch.delenv("COBALT_DOTENV_TEST", raising=False)
    load_config.cache_clear()

    try:
        load_config()
        assert os.getenv("COBALT_DOTENV_TEST") == "loaded"
    finally:
        load_config.cache_clear()
        os.environ.pop("COBALT_DOTENV_TEST", None)


def test_load_config_resolves_environment_values(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Override YAML values and preserve their scalar types."""
    monkeypatch.setenv("APP_NAME", "Env Cobalt")
    monkeypatch.setenv("APP_DEBUG", "false")
    monkeypatch.setenv("DB_PORT", "6543")
    monkeypatch.setenv("MAIL_FROM", "Env <env@example.com>")
    load_config.cache_clear()

    try:
        settings = load_config()
        assert settings.get("app.name") == "Env Cobalt"
        assert settings.get("app.debug") is False
        assert settings.get("database.connections.postgres.port") == 6543
        assert settings.get("mail.from") == "Env <env@example.com>"
    finally:
        load_config.cache_clear()


def test_resolve_coerces_environment_scalars(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Convert booleans, numbers and null values from the environment."""
    monkeypatch.setenv("COBALT_TEST_BOOL", "true")
    monkeypatch.setenv("COBALT_TEST_INT", "42")
    monkeypatch.setenv("COBALT_TEST_FLOAT", "1.5")
    monkeypatch.setenv("COBALT_TEST_HOST", "db")
    monkeypatch.delenv("COBALT_TEST_MISSING", raising=False)

    assert _resolve("${COBALT_TEST_BOOL}") is True
    assert _resolve("${COBALT_TEST_INT}") == 42
    assert _resolve("${COBALT_TEST_FLOAT}") == 1.5
    assert _resolve("${COBALT_TEST_NULL:-null}") is None
    assert _resolve("${COBALT_TEST_MISSING:-fallback}") == "fallback"
    assert _resolve("${COBALT_TEST_HOST}:5432") == "db:5432"
    assert (
        _resolve(
            "${COBALT_TEST_MISSING:-x}:${COBALT_TEST_HOST}",
        )
        == "x:db"
    )


def test_resolve_walks_nested_values(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Resolve placeholders inside nested mappings and sequences."""
    monkeypatch.setenv("COBALT_TEST_VALUE", "7")

    assert _resolve({"values": ["${COBALT_TEST_VALUE}"]}) == {
        "values": [7],
    }
