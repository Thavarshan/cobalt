"""Application key generation and storage.

This module implements the application key generation and storage.
"""

from __future__ import annotations

import base64
import re
import secrets
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pathlib import Path

APP_KEY_PATTERN = re.compile(r"^APP_KEY=.*$", re.MULTILINE)


def generate_key() -> str:
    """Return a new random application key.

    Returns:
        A new random application key.
    """
    return "base64:" + base64.b64encode(secrets.token_bytes(32)).decode()


def write_app_key(path: Path, key: str, *, example: Path | None = None) -> None:
    """Write ``key`` to the ``APP_KEY`` entry in ``path``.

    When ``path`` does not exist yet, it is seeded from ``example`` if
    available so the remaining environment values are preserved.
    """
    if path.exists():
        content = path.read_text(encoding="utf-8")
    elif example is not None and example.exists():
        content = example.read_text(encoding="utf-8")
    else:
        content = ""

    line = f"APP_KEY={key}"
    if APP_KEY_PATTERN.search(content):
        content = APP_KEY_PATTERN.sub(line, content, count=1)
    else:
        if content and not content.endswith("\n"):
            content += "\n"
        content += line + "\n"

    path.write_text(content, encoding="utf-8")
