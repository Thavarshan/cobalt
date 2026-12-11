# Cobalt

An experimental high-throughput AI workflow engine.

## Requirements

- Python 3.12 or newer
- [uv](https://docs.astral.sh/uv/)

## Installation

```bash
git clone <repository-url>
cd cobalt
uv sync
```

## Usage

Start the HTTP server:

```bash
uv run cobalt serve
```

The application is then available at `http://127.0.0.1:8000`, with:

- `GET /up` — health check
- `POST /api/v1/register` — register and receive a JWT
- `POST /api/v1/login` — authenticate and receive a JWT
- `GET /api/v1/me` — current user (requires a token)
- `POST /api/v1/logout` — end the request (requires a token)
- `/api/v1/users` — user CRUD (requires a token)
- `/docs` — OpenAPI documentation

## Authentication

Authentication uses stateless JSON Web Tokens. Register or log in to obtain
a token:

```bash
curl -X POST http://127.0.0.1:8000/api/v1/register \
  -H 'Content-Type: application/json' \
  -d '{"name":"Ada","email":"ada@example.com","password":"password123"}'
```

Send the token as a bearer credential on protected routes:

```bash
curl http://127.0.0.1:8000/api/v1/me \
  -H "Authorization: Bearer <token>"
```

JWT settings live in `src/cobalt/config/auth.yaml` (`secret`, `algorithm`,
`ttl`, `issuer`). Change the secret before deploying.

## Middleware

The default stack is defined in `src/cobalt/app/http/middleware/` and
configured from `src/cobalt/config/http.yaml`:

- `CorsMiddleware` — configurable CORS and preflight handling.
- `ProfilingMiddleware` — adds a `Server-Timing` header and logs slow requests.
- `RequestLogMiddleware` — structured request logging.
- `ForceJsonMiddleware` — rejects browser/HTML requests with `406` and non-JSON bodies with `415`.
- `AuthenticateMiddleware` — enforces bearer authentication on configured protected prefixes, with public paths exempted.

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
They depend on the `Mailer`, `Notifier` and `Broadcaster` contracts, so the
default log-based transports can be replaced without touching business logic.
Add a listener by registering it in `EventServiceProvider.dispatcher()`.

## Contracts and concerns

Contracts live in `src/cobalt/app/contracts/` and are bound to concrete
implementations in the service providers:

| Contract            | Default implementation  |
| ------------------- | ----------------------- |
| `UserRepository`  | `SqlUserRepository`   |
| `UserManager`     | `UserService`         |
| `Authenticator`   | `AuthService`         |
| `TokenService`    | `JwtService`          |
| `Hasher`          | `BcryptHasher`        |
| `EventDispatcher` | `SyncEventDispatcher` |
| `Mailer`          | `LogMailer`           |
| `Notifier`        | `LogNotifier`         |
| `Broadcaster`     | `LogBroadcaster`      |

Reusable model and service behavior belongs in `src/cobalt/app/concerns/`:
`HasTimestamps`, `Notifiable` and `DispatchesEvents`.

Print application information:

```bash
uv run cobalt about
```

Run database migrations:

```bash
uv run cobalt migrate
uv run cobalt migrate:rollback
```

Seed the database:

```bash
uv run cobalt db:seed
```

Migrations live in `src/cobalt/database/migrations/` and are executed with
Alembic through an async SQLAlchemy engine (`psycopg`). The connection is
read from `config/database.yaml`; set that to match your Postgres instance
before migrating.

```bash
uv run alembic revision --autogenerate -m "add a table"
```

Factories (`src/cobalt/database/factories/`) build model instances and
seeders (`src/cobalt/database/seeders/`) populate the database. The
`UserFactory` and `UserSeeder` are wired to the `User` model and resolved
from the container.

## Structure

The layout mirrors a Laravel application:

| Path                                     | Purpose                                                  |
| ---------------------------------------- | -------------------------------------------------------- |
| `src/cobalt/bootstrap/app.py`          | Application builder (like `bootstrap/app.php`)         |
| `src/cobalt/bootstrap/providers.py`    | Registered providers (like `bootstrap/providers.php`)  |
| `src/cobalt/config/*.yaml`             | Configuration files (like `config/*.php`)              |
| `src/cobalt/routes/api/v1/__init__.py` | API routes (like `routes/api.php`)                     |
| `src/cobalt/routes/console/`           | Console commands (like `routes/console.php`)           |
| `src/cobalt/app/http/controllers/`     | Controllers                                              |
| `src/cobalt/app/http/requests/`        | Validated request payloads                               |
| `src/cobalt/app/http/resources/`       | API resources                                            |
| `src/cobalt/app/http/middleware/`      | HTTP middleware                                          |
| `src/cobalt/app/auth/`                 | Guards and JWT tokens                                    |
| `src/cobalt/app/exceptions/`           | Exception classes and HTTP rendering                     |
| `src/cobalt/app/contracts/`            | Repository, service and infrastructure contracts         |
| `src/cobalt/app/concerns/`             | Reusable model and service behavior                      |
| `src/cobalt/app/providers/`            | Service providers (Dishka)                               |
| `src/cobalt/app/actions/`              | Single-purpose use cases                                 |
| `src/cobalt/app/services/`             | Business logic                                           |
| `src/cobalt/app/repositories/`         | Data access                                              |
| `src/cobalt/app/events/`               | Domain events and the dispatcher                         |
| `src/cobalt/app/listeners/`            | Event listeners for mail, notifications and broadcasting |
| `src/cobalt/app/mail/`                 | Mail messages and transports                             |
| `src/cobalt/app/notifications/`        | User notifications                                       |
| `src/cobalt/app/broadcasting/`         | Realtime broadcast transports                            |
| `src/cobalt/app/support/`              | Hashing helpers                                          |
| `src/cobalt/app/models/`               | ORM models                                               |
| `src/cobalt/database/`                 | Migrations, factories, seeders                           |
| `alembic.ini`                          | Alembic configuration                                    |

Configuration is read from `config/*.yaml` through a dot-notation
`config()` helper, so the YAML files stay the source of truth.

## Development

Install development dependencies:

```bash
uv sync --group dev
```

Run tests:

```bash
uv run pytest
```

Run linting and formatting:

```bash
uv run ruff check .
uv run ruff format --check .
```

Run type checking:

```bash
uv run mypy src tests
```

## License

This project is licensed under the MIT License.
