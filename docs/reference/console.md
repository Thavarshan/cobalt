# Console commands

The `cobalt` command is installed by the package and exposed through
`Makefile` targets. The entry point is `cobalt.__main__:main`.

```bash
uv run cobalt --help
```

With no subcommand, the CLI prints help and exits successfully.

## Server

```bash
cobalt serve [--host HOST] [--port PORT] [--reload]
```

Starts Uvicorn with the `cobalt.bootstrap.app:create_app` factory.

| Option | Default | Meaning |
| --- | --- | --- |
| `--host` | `127.0.0.1` | Bind address |
| `--port` | `8000` | Bind port |
| `--reload` | off | Reload on file changes |

```bash
make serve
make serve HOST=0.0.0.0 PORT=8080 RELOAD=1
```

## Queue worker

```bash
cobalt queue:work [--queue NAME] [--concurrency N] [--once]
```

| Option | Default | Meaning |
| --- | --- | --- |
| `--queue` | all queues | Drain one queue |
| `--concurrency` | `queue.concurrency` | Worker tasks in this process |
| `--once` | off | Process one job per task, then exit |

```bash
make queue-work
make queue-work ARGS="--once --queue mail --concurrency 8"
```

The worker runs until interrupted. On cancellation, tasks are cancelled
and awaited; in-flight reservations are released when the database
operation completes or become stale after `queue.retry_after`.

## Application information

```bash
cobalt about
```

Prints the configured name and environment:

```text
Cobalt (local)
```

```bash
make about
```

## Application key

```bash
cobalt key:generate
```

Writes a new `APP_KEY=base64:...` value to the project `.env`. If `.env`
does not exist, it is seeded from `.env.example` when available.

```bash
make key-generate
```

## Migrations

```bash
cobalt migrate           # upgrade to head
cobalt migrate:rollback  # downgrade one revision
```

```bash
make migrate
make migrate-rollback
```

The following targets call Alembic directly rather than a `cobalt`
subcommand:

```bash
make migrate-current   # uv run alembic current
make migrate-history   # uv run alembic history
make migration NAME="add posts"  # autogenerate a revision
```

Alembic locates `alembic.ini` by searching upward from the working
directory and then from the package location. For an installed wheel,
`alembic.ini` must be present in the working tree or the command fails.

## Seeding

```bash
cobalt db:seed
```

Builds the container, opens a request scope, resolves `DatabaseSeeder`, and
runs the default seeders. `UserSeeder` creates ten users with hashed
passwords.

```bash
make seed
```

## Queue inspection

```bash
cobalt queue:status
```

Prints:

```text
Pending jobs: 3
Failed jobs: 1
```

```bash
cobalt queue:clear
```

Deletes every waiting job and prints the removed count. Failed jobs are
retained.

```bash
make queue-status
make queue-clear
```

## Command registry

Named commands live in `cobalt.routes.console.COMMANDS`:

| Command | Function |
| --- | --- |
| `about` | `about` |
| `key:generate` | `key_generate` |
| `migrate` | `migrate` |
| `migrate:rollback` | `migrate_rollback` |
| `db:seed` | `seed` |
| `queue:status` | `queue_status` |
| `queue:clear` | `queue_clear` |

`serve` and `queue:work` are special-cased in `__main__.py` because they
take options. To add a command, write a callable in
`routes/console/__init__.py` and add it to the dictionary. A command that
needs async work can follow the `asyncio.run(_command())` pattern used by
seeding and queue inspection.

## Make target map

| Target | Runs |
| --- | --- |
| `make install` | `uv sync --group dev` |
| `make serve` | `uv run cobalt serve` |
| `make about` | `uv run cobalt about` |
| `make key-generate` | `uv run cobalt key:generate` |
| `make migrate` | `uv run cobalt migrate` |
| `make migrate-rollback` | `uv run cobalt migrate:rollback` |
| `make migrate-current` | `uv run alembic current` |
| `make migrate-history` | `uv run alembic history` |
| `make migration` | `uv run alembic revision --autogenerate` |
| `make seed` | `uv run cobalt db:seed` |
| `make queue-work` | `uv run cobalt queue:work $(ARGS)` |
| `make queue-status` | `uv run cobalt queue:status` |
| `make queue-clear` | `uv run cobalt queue:clear` |
| `make docs-serve` | `uv run zensical serve` |
| `make docs-build` | `uv run zensical build --strict` |

Run `make` or `make help` for the full annotated list, including quality
and CI targets.
