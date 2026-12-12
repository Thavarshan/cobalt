# Cobalt

[![CI](https://github.com/Thavarshan/cobalt/actions/workflows/ci.yml/badge.svg)](https://github.com/Thavarshan/cobalt/actions/workflows/ci.yml)

An experimental high-throughput AI workflow engine.

## Requirements

- Python 3.12, 3.13, or 3.14
- [uv](https://docs.astral.sh/uv/)

## Installation

```bash
git clone <repository-url>
cd cobalt
make install
```

## Usage

Start the HTTP server:

```bash
make serve
```

The application is then available at `http://127.0.0.1:8000`, with:

- `GET /health` and `GET /up` — database readiness checks
- `POST /v1/register` — register and receive a JWT
- `POST /v1/login` — authenticate and receive a JWT
- `GET /v1/me` — current user (requires a token)
- `POST /v1/logout` — end the request (requires a token)
- `GET /v1/models` — available AI models (requires a token)
- `POST /v1/workflows/runs` — queue an AI workflow run (requires a token, throttled)
- `GET /v1/workflows/runs/{run_id}` — inspect a run's status and response (owner only)
- `/v1/users` and `/v1/users/{user_id}` — the current user's record: list (self only), show, update and delete (requires a token; other users' records return `403`)
- `/docs` — OpenAPI documentation

With Docker: `cp .env.example .env && docker compose up --build` starts
Postgres, Redis, and the app (migrations run on start) at
`http://127.0.0.1:8000`.

## Commands

The `Makefile` is the entry point for running the application. Run `make` or
`make help` to list every target.

| Command                    | Description                                          |
| -------------------------- | ---------------------------------------------------- |
| `make install`             | Install development dependencies                     |
| `make serve`               | Run the HTTP server                                  |
| `make about`               | Show the application name and environment            |
| `make key-generate`        | Generate the application key in `.env`               |
| `make test`                | Run the test suite                                   |
| `make unit-test`           | Run unit tests only                                  |
| `make integration-test`    | Run integration tests (real Postgres)                |
| `make coverage`            | Test suite with the 95% branch coverage gate         |
| `make lint`                | Check code style and imports                         |
| `make format`              | Fix code style and imports                           |
| `make types`               | Strict Pyright on production code                    |
| `make typecheck`           | Strict Mypy on source and tests                      |
| `make security`            | Bandit, pip-audit, license and secret checks         |
| `make docker-check`        | Build Docker images and verify `/health`             |
| `make check`               | Run every mandatory local quality gate               |
| `make ci`                  | `make check` plus security and pre-commit hooks      |
| `make migrate`             | Run every pending database migration                 |
| `make migrate-rollback`    | Roll back the latest migration                       |
| `make migrate-current`     | Show the current migration                           |
| `make migrate-history`     | Show the migration history                           |
| `make migration`           | Create a migration (`NAME="add a table"`)            |
| `make seed`                | Seed the database                                    |
| `make queue-work`          | Run the queue worker                                 |
| `make queue-status`        | Show waiting and failed job counts                     |
| `make queue-clear`         | Remove every waiting job                             |
| `make clean`               | Remove caches and build artifacts                    |

Server and worker options are passed as variables or arguments:

```bash
make serve HOST=0.0.0.0 PORT=8080 RELOAD=1
make queue-work ARGS="--once --queue mail --concurrency 8"
make test ARGS="-k queue"
```

## Authentication

Authentication uses stateless JSON Web Tokens. Register or log in to obtain
a token:

```bash
curl -X POST http://127.0.0.1:8000/v1/register \
  -H 'Content-Type: application/json' \
  -d '{"name":"Ada","email":"ada@example.com","password":"password123"}'
```

Send the token as a bearer credential on protected routes:

```bash
curl http://127.0.0.1:8000/v1/me \
  -H "Authorization: Bearer <token>"
```

JWT settings live in `src/cobalt/config/auth.yaml` (`secret`, `algorithm`,
`ttl`, `issuer`). Change the secret before deploying.

## Email

Transactional email is delivered through Resend and is plain text only.
Configure the sender and API credentials in `src/cobalt/config/mail.yaml`:

```yaml
default: resend
from: "Cobalt <noreply@example.com>"
resend:
  api_key: ""
  base_url: https://api.resend.com
```

`RESEND_API_KEY` and `MAIL_FROM` override those values from the environment.
When no API key is configured, delivery is skipped and a warning is logged.
Delivery failures are logged without failing the originating request.

## Middleware

The default stack is defined in `src/cobalt/app/http/middleware/` and
configured from `src/cobalt/config/http.yaml`:

- `CorsMiddleware` — configurable CORS and preflight handling.
- `ProfilingMiddleware` — adds a `Server-Timing` header and logs slow requests.
- `RequestLogMiddleware` — structured request logging.
- `ForceJsonMiddleware` — rejects browser/HTML requests with `406` and non-JSON bodies with `415`.

Authentication and throttling are per-route middleware, declared Laravel-style
in `src/cobalt/routes/api/v1/__init__.py` with `.middleware(...)`:
`authenticate` requires a valid bearer token (decoded once and cached on the
request so controllers reuse the same user), and `throttle` limits repeated
requests per client (`429` when exceeded, limits in `config/http.yaml`).

## Error handling

Every exception passes through a single handler in
`src/cobalt/app/exceptions/error_handler.py`, including validation failures,
HTTP exceptions, domain errors and unexpected failures. Error responses use a
consistent JSON envelope:

```json
{
  "code": "validation_error",
  "message": "The request payload is invalid.",
  "errors": {
    "email": ["Invalid email address."]
  }
}
```

Domain errors declare their own status, code and headers on the exception
class, so adding a new error does not require a new handler. The same handler
logs client failures as warnings and server failures as errors with a stack
trace, including the request method, path and status.

## Events and listeners

The application is partially event driven. Services dispatch immutable domain
events and the `EventServiceProvider` maps each event to its listeners:

| Event                 | Listeners                                           |
| --------------------- | --------------------------------------------------- |
| `UserRegistered`    | welcome email, notification, broadcast, log         |
| `UserUpdated`       | account-updated email, notification, broadcast, log |
| `UserDeleted`       | account-deleted email, notification, broadcast, log |
| `UserAuthenticated` | log                                                 |
| `UserLoggedOut`     | log                                                 |

Listeners are small single-purpose classes in `src/cobalt/app/listeners/`.
The account email listeners depend on the `JobDispatcher` contract and enqueue
jobs rather than sending inline, so the request returns before any external
delivery happens. Notification and broadcasting listeners depend on the
`Notifier` and `Broadcaster` contracts, so the default transports can be
replaced without touching business logic. Add a listener by registering it in
`EventServiceProvider.dispatcher()`.

## Queued jobs

Jobs are classes in `src/cobalt/app/jobs/` that extend `Job` and implement an
async `handle` method. Job data is stored as a validated payload, so jobs are
durable across restarts and can run in a separate worker process.

```python
from cobalt.app.jobs import Job


class ReindexDocuments(Job):
    queue = "default"
    tries = 3
    backoff = (5, 30, 120)
    timeout = 60

    batch_id: int

    async def handle(self, documents: DocumentService) -> None:
        await documents.reindex(self.batch_id)
```

Queue a job by depending on the `JobDispatcher` contract:

```python
from cobalt.app.contracts import JobDispatcher


class ReindexAction:
    def __init__(self, jobs: JobDispatcher) -> None:
        self.jobs = jobs

    async def execute(self, batch_id: int) -> None:
        await self.jobs.dispatch(ReindexDocuments(batch_id=batch_id))
```

Handlers may declare service dependencies in their signature. The worker
resolves each annotation from a request-scoped container before calling the
job, so handlers receive the same services as controllers and actions. Jobs
are persisted in the `jobs` table and reserved atomically by workers.

Run a worker:

```bash
make queue-work
make queue-work ARGS="--once"
make queue-work ARGS="--queue mail --concurrency 8"
```

Inspect or clear waiting jobs:

```bash
make queue-status
make queue-clear
```

Worker concurrency is configurable in `src/cobalt/config/queue.yaml`
(`concurrency`, `poll_interval`, `retry_after`). The worker also honours each
job's `tries`, `backoff` and `timeout` settings. Failed jobs are released for
another attempt until their tries are exhausted, then recorded in the
`failed_jobs` table for inspection (`make queue-status` shows the count).

## Concurrency and parallelism

The worker processes I/O-bound jobs concurrently with asyncio. For larger
async fan-out inside a handler, use `concurrent_map`:

```python
from cobalt.app.support.concurrency import concurrent_map

results = await concurrent_map(fetch_document, document_ids, limit=10)
```

For CPU-bound work, use `parallel_map`, which runs the function in separate
processes:

```python
from cobalt.app.support.parallel import parallel_map

scores = await parallel_map(score_document, documents, max_workers=4)
```

Both helpers hide their executor management and preserve input order.

## Garbage collection

`cobalt.app.support.garbage` tunes CPython's generational collector from
`config/gc.yaml` at startup and freezes long-lived startup objects so future
collections skip them. The queue worker periodically collects cyclic garbage
off the event loop (`queue.gc_every_jobs`, default 100 processed jobs), and
the application sweeps once more at shutdown. Per-request collection is
deliberately not done: short-lived request cycles are handled efficiently by
the generational collector, and a full collection per request costs more
than it saves.

## Cache

Responses and resolutions that are expensive to recompute are cached
behind the `Cache` contract (`src/cobalt/app/contracts/cache.py`),
selected by `cache.default` in `src/cobalt/config/cache.yaml`:

- `redis` (default): shared values in Redis via `REDIS_URL`, visible to
  every web and worker process. Docker Compose starts a Redis service
  and points the app at it.
- `memory`: process-local values for development and tests.

Web side: the authenticated user resolved from a bearer token is
cached briefly (`cache.user_ttl`, default 60s) so repeated requests
skip the database lookup; `UserService` evicts the snapshot whenever
a user is updated, deleted, or has their tokens revoked.

AI side: chat completions are cached by model plus prompt digest
(`cache.ai_ttl`, default 3600s), so identical prompts on the same
model do not cost another model call.

Cache failures never break the calling operation: reads fall back to
the database or model, and writes are best-effort. Values are stored
as strings; callers serialize (JSON) what they cache.

## AI workflows

AI workflows run on LangGraph and LangChain. Queue a run with
`POST /v1/workflows/runs` (requires a token, throttled like the auth
endpoints); it returns `202` with the job identifier and executes in the
`ai` queue:

```bash
curl -X POST http://127.0.0.1:8000/v1/workflows/runs \
  -H "Authorization: Bearer <token>" \
  -H 'Content-Type: application/json' \
  -d '{"prompt": "Summarize Cobalt", "model": "gpt-4o-mini"}'
make queue-work ARGS="--queue ai"
```

Runs are persisted: `GET /v1/workflows/runs/{run_id}` returns the status
(`queued`/`running`/`completed`/`failed`), prompt, model, response and error,
and only the owning user can read a run.

`model` is optional and defaults to `models.default` in
`src/cobalt/config/models.yaml`; unknown identifiers are rejected with
`422`. Provider settings live in `src/cobalt/config/ai.yaml`:
`OPENAI_API_KEY`, `OPENAI_BASE_URL` and `AI_TEMPERATURE` come from the
environment. Graph checkpointing defaults to in-memory
(`AI_CHECKPOINT=memory`); set `AI_CHECKPOINT=postgres` in production to
persist LangGraph checkpoints in the application database.

## Helpers

Small Laravel-style utilities live in `src/cobalt/app/support/helpers.py`:

```python
from cobalt.app.support.helpers import abort_if, retry, tap

user = tap(user, lambda record: logger.info("user_loaded", id=record.id))
payload = retry(3, fetch_payload, delay=0.25)
abort_if(not user.active, 403, "The account is inactive.")
```

`retry_async` is the async variant. `once` memoizes a function by its
arguments, while `blank`, `filled`, `transform`, `head` and `last` cover
common value handling.

For expected failures, `attempt` awaits a value and returns the outcome as
data instead of raising. The caller names the failures to catch; anything
else (including programming errors and task cancellation) propagates:

```python
from cobalt.app.support.attempt import Err, Ok, attempt

match await attempt(fetch_user(user_id), catch=TimeoutError):
    case Ok(user):
        print(user.name)
    case Err(error):
        logger.warning("User lookup timed out", exc_info=error)
```

`Ok` and `Err` are distinct types, so a successful `None` can never be
mistaken for a failure. This is similar to Laravel's `rescue()`, except it
returns the error rather than a fallback value. If the handling is used only
once, a plain `try`/`except` is simpler and more idiomatic Python.

Shared validation patterns live separately from the HTTP layer in
`src/cobalt/app/rules/`, so request payloads do not import rules from each
other.

## Contracts and concerns

Contracts live in `src/cobalt/app/contracts/` and are bound to concrete
implementations in the service providers. Only interfaces and protocols live
here; reusable base classes such as `Factory` and `Seeder` live with the
database layer they support (`database/factories/factory.py` and
`database/seeders/seeder.py`). The default bindings are:

| Contract            | Default implementation  |
| ------------------- | ----------------------- |
| `UserRepository`  | `SqlUserRepository`   |
| `WorkflowRunRepository` | `SqlWorkflowRunRepository` |
| `UserManager`     | `UserService`         |
| `Authenticator`   | `AuthService`         |
| `TokenService`    | `JwtService`          |
| `Hasher`          | `BcryptHasher`        |
| `EventDispatcher` | `SyncEventDispatcher` |
| `JobDispatcher`   | `QueueDispatcher`     |
| `Mailer`          | `ResendMailer`        |
| `Notifier`        | `LogNotifier`         |
| `Broadcaster`     | `LogBroadcaster`      |
| `ChatModelFactory` | `LangChainChatModelFactory` |

Transport contracts are bound by dedicated providers: `MailServiceProvider`,
`NotificationServiceProvider` and `BroadcastingServiceProvider`. Event and
listener wiring lives in `EventServiceProvider`.

Reusable model and service behavior belongs in `src/cobalt/app/concerns/`:
`HasTimestamps`, `DispatchesEvents` and `AuthorizesRequests`
(the base controller's authorization trait). Authorization decisions live in
`src/cobalt/app/policies/` (`UserPolicy`), mirroring Laravel: controllers call
`authorize("update", current_user, record)` and the trait raises `403` when
the policy denies it.

Print application information:

```bash
make about
```

Run database migrations:

```bash
make migrate
make migrate-rollback
```

Seed the database:

```bash
make seed
```

Migrations live in `src/cobalt/database/migrations/` and are executed with
Alembic through an async SQLAlchemy engine (`psycopg`). The connection is
read from `config/database.yaml`; set that to match your Postgres instance
before migrating.

```bash
make migration NAME="add a table"
```

Factories (`src/cobalt/database/factories/`) build model instances and
seeders (`src/cobalt/database/seeders/`) populate the database. The
`UserFactory` and `UserSeeder` are wired to the `User` model and resolved
from the container.

Write methods (`add`/`save`/`delete`) run in a transaction by default,
managed inside the repository layer. Multi-write repository operations can
wrap their writes in the same Laravel-style transaction context manager —
committing on success, rolling back on error, nesting as SAVEPOINTs:

```python
# inside a repository method composing several writes
async with self.transaction():
    await self.save(first)
    await self.save(second)
```

## Environment

Copy the example file and adjust it for your machine:

```bash
cp .env.example .env
```

`.env` is loaded before the YAML files and is ignored by git. Configuration
files reference environment values with `${VAR}` or `${VAR:-default}`
placeholders, so the YAML files stay the source of truth while secrets and
machine-specific settings come from the environment:

```yaml
debug: "${APP_DEBUG:-false}"
```

The main groups are `APP_*`, `DB_*`, `AUTH_*`/`JWT_*`, `MAIL_*`/`RESEND_*`,
`QUEUE_*` and `LOG_*`. See `.env.example` for the complete list and defaults.

Generate the application key after creating `.env`:

```bash
make key-generate
```

The command writes a random `APP_KEY` to `.env`. The application key signs
JWTs when `JWT_SECRET` is not set, so keep it secret and stable per
environment. `JWT_SECRET` remains available as an optional override.

## Structure

The layout follows a layered application structure:

| Path                                     | Purpose                                                  |
| ---------------------------------------- | -------------------------------------------------------- |
| `src/cobalt/bootstrap/app.py`          | Application builder                                      |
| `src/cobalt/bootstrap/providers.py`    | Registered providers                                     |
| `src/cobalt/config/*.yaml`             | Configuration files                                      |
| `src/cobalt/routes/api/v1/__init__.py` | API routes                                          |
| `src/cobalt/routes/console/`           | Console commands                                         |
| `src/cobalt/app/http/controllers/`     | Controllers                                              |
| `src/cobalt/app/rules/`                | Shared validation rules                                  |
| `src/cobalt/app/http/requests/`        | Validated request payloads                               |
| `src/cobalt/app/http/resources/`       | API resources                                            |
| `src/cobalt/app/http/middleware/`      | HTTP middleware                                          |
| `src/cobalt/app/auth/`                 | Guards and JWT tokens                                    |
| `src/cobalt/app/exceptions/`           | Exception classes and HTTP rendering                     |
| `src/cobalt/app/contracts/`            | Repository, service and infrastructure contracts         |
| `src/cobalt/app/concerns/`             | Reusable model and service behavior                      |
| `src/cobalt/app/policies/`             | Authorization policies                                   |
| `src/cobalt/app/providers/`            | Service providers (Dishka)                               |
| `src/cobalt/app/actions/`              | Single-purpose use cases                                 |
| `src/cobalt/app/services/`             | Business logic                                           |
| `src/cobalt/app/repositories/`         | Data access                                              |
| `src/cobalt/app/events/`               | Domain events and the dispatcher                         |
| `src/cobalt/app/listeners/`            | Event listeners for mail, notifications and broadcasting |
| `src/cobalt/app/jobs/`                 | Queued jobs                                              |
| `src/cobalt/app/queue/`                | Queue persistence, dispatching and workers               |
| `src/cobalt/app/mail/`                 | Mail messages and transports                             |
| `src/cobalt/app/notifications/`        | User notifications                                       |
| `src/cobalt/app/broadcasting/`         | Realtime broadcast transports                            |
| `src/cobalt/app/ai/`                   | LangChain chat models and LangGraph workflows            |
| `src/cobalt/app/support/`              | Keys, hashing, paths, attempt, garbage and concurrency helpers |
| `src/cobalt/app/models/`               | ORM models                                               |
| `src/cobalt/database/`                 | Migrations, factories, seeders                           |
| `alembic.ini`                          | Alembic configuration                                    |

Configuration is read from `config/*.yaml` through a dot-notation
`config()` helper, so the YAML files stay the source of truth. Log level and
JSON output are controlled by `src/cobalt/config/logging.yaml` and applied
at startup by `LoggingServiceProvider`. The model catalog is configured in
`src/cobalt/config/models.yaml`. Queue worker concurrency and retry timing are
configured in `src/cobalt/config/queue.yaml`.

## Development

Install development dependencies:

```bash
make install
```

Run tests (requires a running Postgres — the suite uses a `<database>_test`
database such as `cobalt_test`, created automatically and truncated between
tests; start a local PostgreSQL server — the bundled Compose `db` service
does not publish port 5432):

```bash
make test
```

Run linting, formatting and type checking:

```bash
make lint
make format
make typecheck
```

Run the complete check, including the test suite:

```bash
make check
```

## Documentation

The documentation site lives in `docs/` and is built with Zensical:

```bash
make docs-serve   # live preview at http://127.0.0.1:8000
make docs-build   # static site in site/
```

## Continuous integration

Every pull request and push to `main` runs `.github/workflows/ci.yml`:
independent, visible jobs for linting, formatting, docstrings, line
length, syntax, strict types (Pyright and Mypy), architecture,
complexity, dead code, duplication, lockfile and workflow policy,
database migrations, and the full suite on Python 3.12, 3.13, and
3.14 against a real Postgres. Unit and integration coverage from
Python 3.12 is combined and must meet the 95% branch-coverage gate.
Security (Bandit, pip-audit, runtime license policy, secret scan),
package build, clean wheel-install smoke tests, and a Docker health
smoke test run in parallel. A final `ci-gate` job succeeds only when
every other job succeeds.

For branch protection, require the status check
**`Gate: All mandatory CI checks`** on `main`.

Run the same verification locally with `make ci`.

## License

This project is licensed under the MIT License.
