# Application lifecycle

Every entry point shares one composition root in
`cobalt.bootstrap`. The HTTP server, console commands, and queue worker
all build the same Dishka container.

## Building the container

```python
from cobalt.bootstrap import create_container

container = create_container()
```

`create_container`:

1. Configures logging from `logging.yaml`.
2. Instantiates every provider in `bootstrap/providers.py`.
3. Appends any extra provider instances passed to
   `create_container(*providers)`.
4. Adds Dishka's FastAPI integration provider.
5. Returns an `AsyncContainer`.

The default provider order is:

```text
LoggingServiceProvider
AppServiceProvider
CacheServiceProvider
DatabaseServiceProvider
QueueServiceProvider
MailServiceProvider
NotificationServiceProvider
BroadcastingServiceProvider
AuthServiceProvider
AiServiceProvider
EventServiceProvider
```

Providers declare application-scoped resources (engine, cache, JWT
service, mailer, worker) and request-scoped objects (session,
repositories, controllers' dependencies, current user). Close the
container on shutdown so generators and Redis clients are released.

## The fluent application builder

`Application` is a small builder around FastAPI:

```python
from cobalt.bootstrap.app import Application
from cobalt.app.exceptions.error_handler import default_exception_handlers
from cobalt.app.http.middleware import default_middleware
from cobalt.routes import api_router

app = (
    Application.configure()                       # load config
    .with_routing(api=api_router(), health=("/health", "/up"))
    .with_middleware(*default_middleware())
    .with_exceptions(default_exception_handlers())
    .create()
)
```

| Method | Effect |
| --- | --- |
| `configure(config=None)` | Create a builder, loading config by default |
| `with_providers(*providers)` | Append Dishka providers before the container is built |
| `with_routing(api=..., health=...)` | Mount an API router and health paths (`None` disables) |
| `with_middleware(*classes)` | Append global middleware classes |
| `with_exceptions(handlers)` | Merge exception-handler mappings |
| `create()` | Build the container and FastAPI app |

`create()` assigns two attributes for runtime access:

- `app.state.container` — the Dishka `AsyncContainer`
- `app.state.config` — the loaded `Config`

It also calls `setup_dishka(container, app)` and applies garbage
collector tuning from `gc.yaml`.

The production factory adds the default stack:

```python
from cobalt.bootstrap.app import create_app

app = create_app()
```

Uvicorn loads it in factory mode:

```bash
uv run cobalt serve --host 127.0.0.1 --port 8000
```

## Lifespan

The application uses an ASGI lifespan context:

```python
@asynccontextmanager
async def _lifespan(app: FastAPI):
    yield
    await app.state.container.close()
    collect_garbage()
```

Startup work is performed lazily by provider factories. On shutdown the
container is closed (finalizing generator-scoped resources such as the
Redis client) and a full garbage collection runs. The database engine is
not explicitly disposed, so it is released when the process exits.

## Health checks

`create_app()` registers `GET /health` and `GET /up`. Both execute
`SELECT 1` on the configured database:

```json
{ "status": "ok" }
```

If the database is unreachable, the response is `503` with the standard
error envelope:

```json
{ "code": "http_error", "message": "Database unavailable." }
```

Health routes are outside `/v1` and do not require authentication.

## Overriding a service

Tests and specialised deployments can replace a provider. The test suite
uses this to point the application at a test engine:

```python
from dishka import Scope, provide
from sqlalchemy.ext.asyncio import AsyncEngine

from cobalt.app.providers.database import DatabaseServiceProvider


class TestDatabaseProvider(DatabaseServiceProvider):
    def __init__(self, engine: AsyncEngine) -> None:
        super().__init__()
        self._engine = engine

    @provide(scope=Scope.APP)
    def engine(self) -> AsyncEngine:
        return self._engine


app = (
    Application.configure()
    .with_routing(api=api_router(), health=("/health", "/up"))
    .with_middleware(*default_middleware())
    .with_exceptions(default_exception_handlers())
    .with_providers(TestDatabaseProvider(engine))
    .create()
)
```

A provider defined later overrides an earlier binding of the same type.

## Extending the application

To add a feature:

1. Define a contract if the application layer needs infrastructure.
2. Implement it in the appropriate package.
3. Register it in a provider under `app/providers/`.
4. Add the provider to `bootstrap/providers.py` if it is new.
5. Wire request handlers through controllers, actions, and services.

See [Routing and controllers](routing.md) for the delivery path and
[Contracts](../reference/contracts.md) for the default bindings.
