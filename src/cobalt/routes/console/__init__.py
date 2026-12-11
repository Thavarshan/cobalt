"""Console route definitions.

Named commands that the console entry point can dispatch.
"""

from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from pathlib import Path
from typing import TYPE_CHECKING

from cobalt.app.support.key import generate_key, write_app_key
from cobalt.config import ENV_FILE, load_config

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator

    from alembic.config import Config as AlembicConfig
    from dishka import AsyncContainer


def _find_alembic_ini() -> Path:
    """Locate ``alembic.ini`` searching upward from cwd and this file.

    Neither starting point works alone in every layout: the
    repository and the Docker image keep the ini at their root,
    while an installed package's parents never reach one.

    Returns:
        Path to the first ``alembic.ini`` found.

    Raises:
        FileNotFoundError: If no ``alembic.ini`` exists upward
            from the working directory or this module.
    """
    seen: set[Path] = set()
    starts = [Path.cwd(), Path(__file__).resolve().parent]
    for start in starts:
        for parent in (start, *start.parents):
            if parent in seen:
                continue
            seen.add(parent)
            candidate = parent / "alembic.ini"
            if candidate.is_file():
                return candidate
    message = "alembic.ini not found from the working directory"
    raise FileNotFoundError(message)


@asynccontextmanager
async def _container() -> AsyncGenerator[AsyncContainer, None]:
    """Open the application container for a console command."""
    from cobalt.bootstrap import create_container

    container = create_container()
    try:
        yield container
    finally:
        await container.close()


def about() -> None:
    """Print basic application information.

    The configured application name and environment are printed.
    """
    config = load_config()
    name = config.get("app.name", "Cobalt")
    environment = config.get("app.env", "local")
    print(f"{name} ({environment})")


def key_generate() -> None:
    """Generate and store a new application key.

    The and store a new application key is generated.
    """
    write_app_key(
        ENV_FILE,
        generate_key(),
        example=ENV_FILE.parent / ".env.example",
    )
    print(f"Application key set successfully in {ENV_FILE}.")


def migrate() -> None:
    """Run all pending database migrations.

    The all pending database migrations is run.
    """
    from alembic import command

    command.upgrade(_alembic_config(), "head")


def migrate_rollback() -> None:
    """Roll back the most recent database migration.

    The most recent database migration is rolled back.
    """
    from alembic import command

    command.downgrade(_alembic_config(), "-1")


def seed() -> None:
    """Seed the database with records.

    The database with records is seeded.
    """
    asyncio.run(_seed())
    print("Database seeding completed successfully.")


async def _seed() -> None:
    """Run the database seeder inside a request scope."""
    from cobalt.database.seeders.database_seeder import DatabaseSeeder

    async with _container() as container, container() as request:
        seeder = await request.get(DatabaseSeeder)
        await seeder.run()


def _alembic_config() -> AlembicConfig:
    """Load the project's ``alembic.ini``.

    Returns:
        Alembic configuration loaded from the located ini.
    """
    from alembic.config import Config

    return Config(str(_find_alembic_ini()))


def queue_work(
    *,
    queue: str | None = None,
    concurrency: int | None = None,
    once: bool = False,
) -> None:
    """Run the queue worker until interrupted or once.

    Args:
        queue: Name of the queue.
        concurrency: Maximum number of concurrent executions.
        once: Whether to process a single item before returning.
    """
    asyncio.run(
        _queue_work(
            queue=queue,
            concurrency=concurrency,
            once=once,
        ),
    )


async def _queue_work(
    *,
    queue: str | None,
    concurrency: int | None,
    once: bool,
) -> None:
    """Resolve the worker from the container and process jobs."""
    from cobalt.app.queue.worker import QueueWorker

    async with _container() as container:
        worker = await container.get(QueueWorker)
        await worker.work(
            queue=queue,
            concurrency=concurrency,
            once=once,
        )


def queue_status() -> None:
    """Print the number of waiting jobs.

    The number of waiting jobs is printed.
    """
    asyncio.run(_queue_status())


async def _queue_status() -> None:
    """Read the queue size from the container."""
    from cobalt.app.queue.database_queue import DatabaseQueue

    async with _container() as container:
        queue = await container.get(DatabaseQueue)
        print(f"Pending jobs: {await queue.size()}")
        print(f"Failed jobs: {await queue.failed_size()}")


def queue_clear() -> None:
    """Remove every waiting job.

    Every waiting job is removed.
    """
    asyncio.run(_queue_clear())


async def _queue_clear() -> None:
    """Clear the queue from the container."""
    from cobalt.app.queue.database_queue import DatabaseQueue

    async with _container() as container:
        queue = await container.get(DatabaseQueue)
        removed = await queue.clear()
        print(f"Removed {removed} job(s).")


COMMANDS = {
    "about": about,
    "key:generate": key_generate,
    "migrate": migrate,
    "migrate:rollback": migrate_rollback,
    "db:seed": seed,
    "queue:status": queue_status,
    "queue:clear": queue_clear,
}
