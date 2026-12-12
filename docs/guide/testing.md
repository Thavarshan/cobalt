# Testing and quality

Cobalt treats tests and static checks as part of the application contract.
The default configuration is strict: 95% branch coverage, 100% docstring
coverage, strict type checking, import boundaries, and complexity limits.

## Test layout

```text
tests/
├── conftest.py          # Application and database fixtures
├── integration/         # HTTP, database, queue, AI, middleware
└── unit/                # Services, helpers, providers, edge cases
```

The suite runs against a real PostgreSQL database. The test database name
is the configured database with a `_test` suffix (`cobalt_test` by
default). It is created automatically when missing, the schema is created
from model metadata, and every table is truncated before each test.

The bundled Compose `db` service does not publish port 5432 to the host,
so run the suite against a local PostgreSQL server (or expose the port
yourself) and point `DB_*` at it:

```bash
# Example: a throwaway server that publishes the default port
docker run --rm \
  -e POSTGRES_PASSWORD=postgres \
  -p 5432:5432 postgres:17-alpine
```

The suite creates the `_test` database when it is missing, so the server
only needs a reachable maintenance connection.

## Running tests

```bash
make test                 # full suite
make unit-test            # tests/unit
make integration-test     # tests/integration
make coverage             # full suite with the 95% gate
make test ARGS="-k queue" # pass pytest arguments
```

Pytest configuration:

```toml
asyncio_mode = "auto"
asyncio_default_fixture_loop_scope = "session"
testpaths = ["tests"]
addopts = [
  "-ra",
  "--strict-markers",
  "--strict-config",
  "--cov=cobalt",
  "--cov-branch",
  "--cov-report=term-missing",
  "--cov-report=xml",
  "--cov-fail-under=95",
]
```

`asyncio_mode = "auto"` means `async def` tests run without a marker.
Unknown markers and unknown config keys fail the run.

## Fixtures

`tests/conftest.py` provides:

| Fixture | Scope | Purpose |
| --- | --- | --- |
| `engine` | session | Test database engine and fresh schema |
| `_reset_database` | autouse | Truncate every table before each test |
| `session` | function | Async session bound to the test database |
| `jwt_config` | function | Deterministic JWT settings |
| `application` | function | FastAPI app with a test database provider |
| `client` | function | `httpx.AsyncClient` bound to the app |

The application fixture replaces `DatabaseServiceProvider.engine` with the
shared test engine and closes the container after the test.

## Writing an integration test

```python
import httpx

from tests.integration.helpers import auth_header, register_user


async def test_me_returns_current_user(client: httpx.AsyncClient) -> None:
    body = await register_user(client)

    response = await client.get(
        "/v1/me",
        headers=auth_header(body["token"]),
    )

    assert response.status_code == 200
    assert response.json()["email"] == "ada@example.com"
```

`register_user` posts the standard registration payload and asserts `201`.
The `client` fixture routes requests through the real middleware stack,
error handlers, routes, services, and database.

## Writing a unit test

Use the doubles in `tests/unit/fakes.py` for transports and dispatchers:

```python
from tests.unit.fakes import RecordingMailer


async def test_welcome_mail_is_sent() -> None:
    mailer = RecordingMailer()

    await SendWelcomeEmailJob(name="Ada", email="ada@example.com").handle(
        mailer,
    )

    assert mailer.messages[0].to == "ada@example.com"
```

Fakes implement the same protocols as production transports, so they
type-check and stay honest when contracts change.

## Quality gates

Run everything locally:

```bash
make check
```

`make check` runs:

| Target | Tool | Checks |
| --- | --- | --- |
| `lint` | Ruff | Lint rules and import ordering |
| `format-check` | Ruff | Formatting without changes |
| `docs-check` | script + Interrogate | Multiline docstrings, 100% documentation |
| `comments-check` | Ruff `ERA001` | No commented-out code |
| `line-length-check` | script | 80-column source limit |
| `syntax-check` | script | Parse files without importing |
| `types` | Pyright | Strict mode over production code |
| `typecheck` | Mypy | Strict mode over source and tests |
| `architecture` | Import Linter | Package dependency contracts |
| `complexity` | Xenon | Cyclomatic complexity and maintainability |
| `dead-code` | Vulture | Unused code at high confidence |
| `duplication` | Pylint | Duplicate code blocks |
| `deps-check` | Deptry | Declared vs imported dependencies |
| `coverage` | Pytest | Tests and 95% branch coverage |
| `build` | Hatch | Wheel and source distribution |

Security checks are separate:

```bash
make security   # Bandit, pip-audit, license policy, secret scan
make hooks-check
make ci         # check + security + pre-commit hooks
```

CI runs the checks as independent jobs (quality, governance, and
migration checks on Python 3.12; unit and integration tests on 3.12,
3.13, and 3.14), combines coverage from 3.12, and adds migration
validation, lockfile validation, CI workflow policy, a Docker health smoke
test, and a clean-wheel install test. `make ci` is the closest local
equivalent, but it does not run every CI-only job.

## Documentation checks

The Python source requires complete docstrings:

```bash
make docs-check
```

Interrogate fails below 100%. `scripts/check_python_standards.py` also
enforces multiline docstrings and the 80-column limit.

The Markdown documentation is built separately:

```bash
make docs-build
```

`zensical build --strict` treats warnings (including broken navigation
targets) as errors.
