# Project structure

Cobalt follows a layered application structure. Delivery code (HTTP and
console) depends on the application layer; the application layer depends
on contracts and domain models; persistence and infrastructure sit behind
those contracts.

## Top level

```text
.
├── alembic.ini                     # Alembic configuration
├── docker-compose.yml              # Postgres, Redis, application
├── Dockerfile                      # Production image
├── Makefile                        # Developer and operations commands
├── pyproject.toml                  # Dependencies and tool configuration
├── zensical.toml                   # Documentation site configuration
├── docs/                           # Markdown documentation (this site)
├── scripts/                        # CI and standards checks
├── src/cobalt/                     # Application source
└── tests/
    ├── integration/                # API, database, queue, AI tests
    └── unit/                       # Focused unit tests
```

## Source tree

```text
src/cobalt/
├── __main__.py                     # `cobalt` console entry point
├── bootstrap/
│   ├── __init__.py                 # Container factory
│   ├── app.py                      # Fluent Application builder / create_app
│   └── providers.py                # Registered provider list
├── config/                         # YAML configuration and loader
├── routes/
│   ├── __init__.py                 # Route facade and /v1 router
│   ├── api/v1/__init__.py          # Endpoint declarations
│   └── console/__init__.py         # Named console commands
├── database/
│   ├── __init__.py                 # Declarative Base and URL builder
│   ├── factories/                  # Model factories
│   ├── migrations/                 # Alembic environment and revisions
│   └── seeders/                    # Database seeders
└── app/
    ├── actions/                    # Single-purpose use cases
    ├── ai/                         # Chat models, factory, LangGraph graph
    ├── auth/                       # Guards, JWT service, AuthResult
    ├── broadcasting/               # Broadcast transports
    ├── cache/                      # Cache keys and backends
    ├── concerns/                   # Reusable behavior (timestamps, events, authorization)
    ├── contracts/                  # Protocols for infrastructure and services
    ├── events/                     # Immutable domain events and dispatcher
    ├── exceptions/                 # Domain errors and the central handler
    ├── http/
    │   ├── controllers/            # Request handlers
    │   ├── middleware/             # Global and per-route middleware
    │   ├── requests/               # Validated request payloads
    │   └── resources/              # Response serializers
    ├── jobs/                       # Queueable job classes
    ├── listeners/                  # Event listeners
    ├── mail/                       # Mail messages and transports
    ├── models/                     # SQLAlchemy ORM models
    ├── notifications/              # Notification value objects and transports
    ├── policies/                   # Authorization policies
    ├── providers/                  # Dishka service providers
    ├── queue/                      # Persistence, dispatch, worker
    ├── repositories/               # SQLAlchemy data access
    ├── rules/                      # Shared validation rules
    ├── services/                   # Business logic
    └── support/                    # Helpers, retries, concurrency, GC, keys
```

## Layer responsibilities

| Layer | Location | Responsibility |
| --- | --- | --- |
| Delivery | `app/http`, `routes` | Parse HTTP, validate input, serialize output |
| Application | `app/actions`, `app/services` | Orchestrate use cases and business rules |
| Domain | `app/models`, `app/events`, `app/policies` | Data shape, events, authorization decisions |
| Contracts | `app/contracts` | Protocols the application depends on |
| Infrastructure | `app/repositories`, `app/queue`, `app/mail`, `app/ai`, `app/cache` | Databases, queues, transports, models |
| Composition | `bootstrap`, `app/providers` | Build the object graph |
| Configuration | `config` | YAML defaults and environment overrides |

## Import boundaries

Architecture contracts in `pyproject.toml` enforce these rules with
`lint-imports`:

- `cobalt.config` does not import application, bootstrap, database, or
  route packages.
- `cobalt.app.contracts` does not import HTTP, providers, bootstrap, or
  routes.
- `cobalt.app.models` does not import actions, HTTP, providers, services,
  bootstrap, or routes.
- `cobalt.app.http` does not import providers, repositories, or
  bootstrap.
- Application packages are acyclic, with documented exceptions for
  type-only imports and the services/ai seam.

Run `make architecture` after changing dependencies between packages.

## Naming conventions

| Kind | Convention | Example |
| --- | --- | --- |
| Controller | `<Name>Controller` | `UserController` |
| Action | `<Verb><Noun>Action` | `RegisterUserAction` |
| Service | `<Noun>Service` | `AuthService` |
| Repository | `Sql<Noun>Repository` | `SqlUserRepository` |
| Request | `<Verb><Noun>Request` | `UpdateUserRequest` |
| Resource | `<Noun>Resource` | `UserResource` |
| Event | `<Noun><PastTenseVerb>` | `UserRegistered` |
| Listener | `<Verb><Noun>` | `SendWelcomeEmail` |
| Job | `<Verb><Noun>Job` | `RunWorkflowJob` |
| Policy | `<Noun>Policy` | `WorkflowRunPolicy` |
| Provider | `<Area>ServiceProvider` | `QueueServiceProvider` |
