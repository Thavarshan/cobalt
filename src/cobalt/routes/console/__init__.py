"""Console route definitions.

Mirrors Laravel's ``routes/console.php``: named commands that the
console entry point can dispatch.
"""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import TYPE_CHECKING

from cobalt.config import load_config

if TYPE_CHECKING:
    from alembic.config import Config as AlembicConfig

PROJECT_ROOT = Path(__file__).resolve().parents[4]


def about() -> None:
    """Print basic application information."""
    config = load_config()
    name = config.get("app.name", "Cobalt")
    environment = config.get("app.env", "local")
    print(f"{name} ({environment})")


def migrate() -> None:
    """Run all pending database migrations."""
    from alembic import command

    command.upgrade(_alembic_config(), "head")


def migrate_rollback() -> None:
    """Roll back the most recent database migration."""
    from alembic import command

    command.downgrade(_alembic_config(), "-1")


def seed() -> None:
    """Seed the database with records."""
    asyncio.run(_seed())
    print("Database seeding completed successfully.")


async def _seed() -> None:
    """Run the database seeder inside a request scope."""
    from cobalt.bootstrap import create_container
    from cobalt.database.seeders.database_seeder import DatabaseSeeder

    container = create_container()
    try:
        async with container() as request:
            seeder = await request.get(DatabaseSeeder)
            await seeder.run()
    finally:
        await container.close()


def _alembic_config() -> AlembicConfig:
    """Load the project's ``alembic.ini``."""
    from alembic.config import Config

    return Config(str(PROJECT_ROOT / "alembic.ini"))


COMMANDS = {
    "about": about,
    "migrate": migrate,
    "migrate:rollback": migrate_rollback,
    "db:seed": seed,
}
