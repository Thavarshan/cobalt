# Installation

## Requirements

- Python **3.12**, **3.13**, or **3.14**
- [uv](https://docs.astral.sh/uv/) for dependency management
- PostgreSQL (Compose and CI use PostgreSQL 17)
- Redis (optional; the default cache driver, but the application fails
  open when Redis is unavailable; Compose uses Redis 7)
- Docker and Docker Compose (optional, for the container workflow)

## Local installation

Clone the repository and install the development environment:

```bash
git clone https://github.com/Thavarshan/cobalt.git
cd cobalt
make install
```

`make install` runs `uv sync --group dev`. It installs the runtime
dependencies, the test/quality tooling, and Zensical (the documentation
generator).

## Create the environment file

```bash
cp .env.example .env
make key-generate
```

`make key-generate` writes a random `base64:` application key to
`APP_KEY` in `.env`. The key signs JWTs when `JWT_SECRET` is not set, so
keep it stable per environment and never commit it.

## Prepare the database

The application reads its connection from
`src/cobalt/config/database.yaml`, which is overridden by `DB_*`
variables in `.env`. Make sure the configured database exists, then run
the migrations:

```bash
make migrate
```

The bundled Compose database does not publish port 5432 to the host, so
run migrations against a local PostgreSQL server or inside the Compose
network:

```bash
# Against a local PostgreSQL server on the configured host and port:
make migrate

# Or inside the Compose network, where DB_HOST resolves to the db service:
docker compose run --rm app cobalt migrate
```

Optionally seed ten fake users:

```bash
make seed
```

## Run the application

```bash
make serve
```

The API is available at `http://127.0.0.1:8000`:

| URL | Purpose |
| --- | --- |
| `GET /health`, `GET /up` | Database readiness probes |
| `GET /docs` | Swagger UI |
| `GET /redoc` | ReDoc |
| `GET /openapi.json` | OpenAPI document |
| `POST /v1/register` | Create a user and receive a JWT |
| `POST /v1/login` | Authenticate and receive a JWT |

Override the bind address or enable auto-reload:

```bash
make serve HOST=0.0.0.0 PORT=8080 RELOAD=1
```

## Run a queue worker

AI workflow runs and account emails are processed asynchronously. Start
at least one worker in a second terminal:

```bash
make queue-work
```

Process a single batch and exit:

```bash
make queue-work ARGS="--once"
```

Drain only a specific queue:

```bash
make queue-work ARGS="--queue ai --concurrency 2"
```

## Docker

Build and start Postgres, Redis, and the application:

```bash
cp .env.example .env
docker compose up --build
```

The application container runs `cobalt migrate` before starting the
server, waits for Postgres and Redis to become healthy, and exposes the
API on `http://127.0.0.1:8000`.

!!! note "Queue worker in Docker"
    `docker-compose.yml` starts the HTTP application only. Run a worker
    as a separate service or process in production, for example:

    ```bash
    docker compose run --rm app cobalt queue:work
    ```

## Documentation site

The documentation in `docs/` is built with Zensical. Zensical is part of
the development dependency group:

```bash
make docs-serve   # live preview at http://127.0.0.1:8000
make docs-build   # build the static site into site/
```

You can also call the tool directly:

```bash
uv run zensical serve
uv run zensical build --strict
```

## Next steps

- Follow the [Quick start](quick-start.md) to register a user and run a
  workflow.
- Read [Configuration](configuration.md) to understand the YAML and
  environment layering.
- Browse the [API reference](../api/index.md) for endpoint contracts.
