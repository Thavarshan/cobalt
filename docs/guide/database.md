# Database

Cobalt uses SQLAlchemy 2.0 asynchronously with `psycopg` and Alembic for
schema migrations. The application and worker use the same engine
configuration and model metadata, but each process opens its own engine.

## Engine and session

`DatabaseServiceProvider` creates one application-scoped `AsyncEngine`
from `database.yaml`:

```yaml
default: postgres
echo: false
connections:
  postgres:
    driver: "postgresql+psycopg"
    host: "127.0.0.1"
    port: 5432
    database: cobalt
    username: postgres
    password: ""
    pool_size: 10
    max_overflow: 20
```

The engine uses `pool_pre_ping=True`. A request-scoped session is provided
per request (and per job):

```python
async with AsyncSession(engine, expire_on_commit=False) as session:
    try:
        yield session
        await session.commit()
    except Exception:
        await session.rollback()
        raise
```

This means a successful request commits at the end; writes that joined an
active transaction are committed together. An exception rolls back the
session, including writes staged by repositories.

`build_database_url(connection)` renders a SQLAlchemy URL from a mapping:
driver, username, password, host, port, and database.

## Models

All models inherit the declarative `Base` from `cobalt.database` and may
mix in `HasTimestamps`:

```python
class HasTimestamps:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )
```

### `users`

| Column | Type | Notes |
| --- | --- | --- |
| `id` | integer | Primary key |
| `name` | varchar(255) | Required |
| `email` | varchar(255) | Unique index |
| `password` | varchar(255) | bcrypt hash |
| `token_version` | integer | Default `0`; incremented to revoke JWTs |
| `created_at`, `updated_at` | timestamptz | Server defaults |

### `jobs`

| Column | Type | Notes |
| --- | --- | --- |
| `id` | uuid | Primary key |
| `queue` | varchar(64) | Indexed |
| `name` | varchar(255) | `module:qualname` |
| `payload` | json | Validated job fields |
| `attempts` | integer | Incremented on reservation |
| `max_attempts` | integer | From `Job.tries` |
| `available_at` | timestamptz | Indexed; reservation gate |
| `reserved_at` | timestamptz | Nullable; stale-reservation gate |
| `reserved_by` | varchar(255) | Worker identifier |
| `timeout` | float | Nullable; per-attempt timeout |
| `backoff` | json | Delay sequence |
| `created_at`, `updated_at` | timestamptz | Server defaults |

### `failed_jobs`

| Column | Type | Notes |
| --- | --- | --- |
| `id` | uuid | Primary key |
| `queue` | varchar(64) | Queue name |
| `name` | varchar(255) | Job import path |
| `payload` | json | Job payload |
| `exception` | varchar(255) | Exception class name |
| `message` | text | Exception message |
| `attempts` | integer | Attempts consumed |
| `created_at`, `updated_at` | timestamptz | Server defaults |

### `workflow_runs`

| Column | Type | Notes |
| --- | --- | --- |
| `id` | uuid | Primary key |
| `user_id` | integer | Indexed; no foreign key |
| `status` | varchar(32) | `queued`, `running`, `completed`, `failed` |
| `model` | varchar(255) | Nullable; value supplied at queue time |
| `prompt` | text | Required |
| `response` | text | Nullable |
| `error` | text | Nullable |
| `created_at`, `updated_at` | timestamptz | Server defaults |

`workflow_runs.user_id` is indexed but not a foreign key. Deleting a user
does not cascade to or remove their runs.

### `rate_limits`

| Column | Type | Notes |
| --- | --- | --- |
| `key` | varchar(255) | Primary key; client + method + path |
| `count` | integer | Fixed-window counter |
| `window_started_at` | timestamptz | Window start |

## Repositories

`Repository[ModelT]` provides generic persistence:

```python
class Repository[ModelT]:
    model: type[ModelT]

    async def find(self, identifier): ...
    async def all(self): ...
    async def first(self): ...
    async def add(self, instance): ...
    async def save(self, instance): ...
    async def delete(self, instance): ...

    @asynccontextmanager
    async def transaction(self): ...
```

Concrete repositories set `model` and add queries:

```python
class SqlUserRepository(Repository[User], UserRepository):
    model = User

    async def find_by_email(self, email: str) -> User | None:
        result = await self.session.scalars(
            select(User).where(User.email == email),
        )
        return result.one_or_none()
```

### Transactions

`transaction()` checks whether the session is already in a transaction:

- if not, it opens one with `session.begin()`;
- if yes, it opens a nested `SAVEPOINT` with `session.begin_nested()`.

`add` and `save` flush and refresh the instance; `delete` flushes without
refreshing. Each helper runs inside `transaction()`: when the session
already has an active transaction (for example after an earlier read), the
write joins it through a `SAVEPOINT` and the request provider commits at
the end. When no transaction is active, the helper starts and commits one
itself. A service may compose several writes atomically:

```python
async with self.transaction():
    await self.save(first)
    await self.save(second)
```

Use `translating_integrity_errors` to map a lost uniqueness race to a
domain error:

```python
async with translating_integrity_errors(
    lambda: EmailAlreadyRegisteredError(user.email),
):
    await repository.save(user)
```

## Migrations

Alembic reads its script location and URL from `alembic.ini` and
`migrations/env.py`; the URL is built from the same configuration as the
application.

```bash
make migrate            # upgrade to head
make migrate-rollback   # downgrade one revision
make migrate-current    # show current revision
make migrate-history    # show history
make migration NAME="add posts"
```

The Docker application container runs `cobalt migrate` before starting the
server.

Add a model to the metadata by importing it in `app/models/__init__.py`
and adding its name to the explicit import list in
`database/migrations/env.py`, then autogenerate a revision. Review
autogenerated migrations; the test suite builds schema from model metadata
with `create_all`, not from migrations, so drift is not caught by tests.

## Factories and seeders

`Factory` builds and persists model instances with Faker:

```python
class UserFactory(Factory[User]):
    model = User

    def definition(self) -> dict[str, Any]:
        return {
            "name": self.faker.name(),
            "email": f"{uuid4().hex}@example.com",
            "password": self.hasher.hash("password"),
        }
```

| Method | Effect |
| --- | --- |
| `make(**overrides)` | Build an unsaved instance |
| `create(**overrides)` | Add and flush one instance |
| `create_many(count, **overrides)` | Add and flush several |

Seeders implement `async def run()`:

```python
class UserSeeder(Seeder):
    def __init__(self, users: UserFactory) -> None:
        self.users = users

    async def run(self) -> None:
        await self.users.create_many(10)
```

`DatabaseSeeder` composes the default seeders. Run them with `make seed`.

## Connection and migration troubleshooting

- Ensure the database in `DB_DATABASE` exists before running migrations.
- Tests create `<database>_test` automatically and need permission to
  connect to the `postgres` maintenance database.
- An unknown `database.default` value produces an obscure failure when
  the engine is created; use a configured connection name.
