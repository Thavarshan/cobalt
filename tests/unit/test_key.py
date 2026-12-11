"""Tests for application key generation."""

from __future__ import annotations

import base64
from typing import TYPE_CHECKING

from cobalt.app.support.key import generate_key, write_app_key

if TYPE_CHECKING:
    from pathlib import Path


def test_generate_key_returns_random_base64() -> None:
    """Produce a unique 32-byte key with the expected prefix."""
    first = generate_key()
    second = generate_key()

    assert first.startswith("base64:")
    assert first != second
    assert len(base64.b64decode(first.removeprefix("base64:"))) == 32


def test_write_app_key_replaces_existing_value(tmp_path: Path) -> None:
    """Replace ``APP_KEY`` without disturbing other environment values."""
    path = tmp_path / ".env"
    path.write_text(
        "APP_NAME=Cobalt\nAPP_KEY=old\nDB_HOST=db\n",
        encoding="utf-8",
    )

    write_app_key(path, "new")

    assert path.read_text(encoding="utf-8") == (
        "APP_NAME=Cobalt\nAPP_KEY=new\nDB_HOST=db\n"
    )


def test_write_app_key_seeds_from_example(tmp_path: Path) -> None:
    """Seed a missing file from the example environment."""
    example = tmp_path / ".env.example"
    example.write_text("APP_NAME=Cobalt\nAPP_KEY=\n", encoding="utf-8")
    path = tmp_path / ".env"

    write_app_key(path, "new", example=example)

    assert path.read_text(encoding="utf-8") == (
        "APP_NAME=Cobalt\nAPP_KEY=new\n"
    )


def test_write_app_key_creates_file(tmp_path: Path) -> None:
    """Create a new environment file when no example is available."""
    path = tmp_path / ".env"

    write_app_key(path, "new")

    assert path.read_text(encoding="utf-8") == "APP_KEY=new\n"


def test_write_app_key_appends_without_trailing_newline(
    tmp_path: Path,
) -> None:
    """Append a key to a file that lacks one and has no final newline."""
    path = tmp_path / ".env"
    path.write_text("APP_NAME=Cobalt", encoding="utf-8")

    write_app_key(path, "new")

    assert path.read_text(encoding="utf-8") == (
        "APP_NAME=Cobalt\nAPP_KEY=new\n"
    )
