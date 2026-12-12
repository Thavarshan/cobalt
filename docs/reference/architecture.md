# Architecture

Cobalt is a layered application with a single composition root. The
architecture optimizes for explicit dependencies, replaceable
infrastructure, and a small number of well-defined seams.

## Composition root

```text
cobalt.bootstrap.create_container()
  ├─ LoggingServiceProvider.configure(load_config())
  ├─ every provider in bootstrap/providers.py
  ├─ FastapiProvider (Dishka integration)
  └─ make_async_container(...)
```

Everything that needs a database session, repository, service, transport,
or configuration receives it from the container. HTTP controllers use
`FromDishka[...]` annotations; job handlers declare their dependencies in
the `handle` signature; console commands resolve objects from a request
scope.

## Request lifecycle

```mermaid
sequenceDiagram
    participant C as Client
    participant M as Global middleware
    participant R as Route dependency
    participant K as Controller
    participant A as Action
    participant S as Service
    participant P as Repository
    participant D as Postgres

    C->>M: HTTP request
    M->>M: CORS, profiling, logging, JSON checks
    M->>R: Dispatched request
    R->>R: authenticate / throttle
    R->>K: Dependency injection
    K->>A: execute(...)
    A->>S: business operation
    S->>P: persist / query
    P->>D: SQL
    S->>S: dispatch domain event
    S-->>K: result
    K-->>C: resource JSON
```

Important properties:

- Global middleware can reject the request before route dependencies run.
- `authenticate` resolves the user once and stores it on `request.state`;
  the request-scoped `User` provider reuses it.
- The request-scoped database session commits when the request scope
  closes. A response is serialized before that final commit in the normal
  FastAPI flow.
- Domain events are dispatched inside the service call, after writes are
  flushed but before the request-level commit.

## Layers

```text
┌─────────────────────────────────────────────┐
│ Delivery: routes, controllers, requests,     │
│ resources, middleware, console               │
├─────────────────────────────────────────────┤
│ Application: actions, services, policies     │
├─────────────────────────────────────────────┤
│ Domain: models, events, contracts            │
├─────────────────────────────────────────────┤
│ Infrastructure: repositories, queue, mail,   │
│ cache, AI, broadcasting, notifications       │
├─────────────────────────────────────────────┤
│ Composition: providers, bootstrap            │
└─────────────────────────────────────────────┘
```

Import-linter contracts enforce the most important edges:

```text
config   ──/──> app, bootstrap, database, routes
contracts ──/──> http, providers, bootstrap, routes
models    ──/──> actions, http, providers, services, bootstrap, routes
http      ──/──> providers, repositories, bootstrap
app packages are acyclic (documented type-only exceptions)
```

## Dependency scopes

| Scope | Lifetime | Examples |
| --- | --- | --- |
| `APP` | Container lifetime | Engine, Redis client, JWT service, mailer, cache, worker, model factory |
| `REQUEST` | One HTTP request or queue job | Session, repositories, services, actions, current user, dispatcher |

The queue worker opens a new request scope per job:

```python
async with self._container() as request:
    dependencies = await JobResolver(request).dependencies(job)
    await job.handle(**dependencies)
```

This keeps job handlers and HTTP controllers on the same service graph.

## Contracts and substitution

The application layer depends on protocols, not concrete transports:

```text
UserManager       → UserService
UserRepository    → SqlUserRepository
Authenticator     → AuthService
TokenService      → JwtService
Mailer            → ResendMailer / LogMailer
Notifier          → LogNotifier
Broadcaster       → LogBroadcaster
JobDispatcher     → QueueDispatcher
WorkflowRunner    → WorkflowService
ChatModelFactory  → LangChainChatModelFactory
Cache             → RedisCache / MemoryCache
RateLimiter       → SqlRateLimitRepository
```

Providers bind each contract once. A later provider can replace a binding,
which is how the test suite swaps in a test database engine.

## State ownership

| State | Owner | Persistence |
| --- | --- | --- |
| Users | `UserService` / `UserRepository` | `users` |
| Workflow runs | `WorkflowService` / repository | `workflow_runs` |
| Queued jobs | `JobRepository` / `DatabaseQueue` | `jobs` |
| Permanently failed jobs | `DatabaseQueue.fail` | `failed_jobs` |
| Rate limits | `SqlRateLimitRepository` | `rate_limits` |
| User cache | `AuthService` / `UserService` | Redis or memory |
| Chat cache | `CachedChatModel` | Redis or memory |
| LangGraph checkpoints | configured checkpointer | memory or Postgres |

Cobalt currently keeps workflow state in two places: the run row and the
job row. They are written in the same request when possible, but there is
no outbox or reconciliation loop. Treat this as an architectural seam and
extend it deliberately (for example, add an idempotency key and a
transition guard).

## Event flow

```text
UserService.create()
  ├─ persist user (flush)
  ├─ dispatch(UserRegistered)
  │   ├─ SendWelcomeEmail → JobDispatcher → jobs table
  │   ├─ NotifyAccountChange → Notifier
  │   ├─ BroadcastUserEvent → Broadcaster
  │   └─ LogUserEvent → structlog
  └─ return user
```

Dispatch is sequential and not isolated. A listener failure propagates to
the service and can fail the request. Mail listeners are deliberately
queue-based; notification and broadcast listeners are inline.

## Queue flow

```text
dispatch(job)
  └─ JobRepository.push()
      └─ JobRecord(queue, name, payload, max_attempts, timeout, backoff,
                   available_at)

worker loop
  └─ reserve()         SELECT ... FOR UPDATE SKIP LOCKED
      └─ snapshot
          ├─ resolve_job(name)
          ├─ from_payload(payload)
          ├─ request scope
          ├─ JobResolver → handle(**deps)
          └─ success | release | fail
```

Reservation is atomic across processes. Retry timing is a property of the
stored job, so changing class defaults affects newly dispatched jobs, not
rows already in the table.

## AI flow

```text
POST /v1/workflows/runs
  └─ RunWorkflowAction
      ├─ insert workflow_runs(status=queued)
      └─ dispatch RunWorkflowJob

worker
  └─ WorkflowService.run
      ├─ status=running
      ├─ LangChainChatModelFactory.create(model)
      │   └─ CachedChatModel(ChatOpenAI)
      ├─ build_workflow_graph(model, checkpointer)
      ├─ graph.ainvoke({prompt, response})
      └─ status=completed | failed
```

The graph is intentionally small: one node that calls
`ChatModel.complete`. The seams that matter are the catalog, the model
factory, the checkpointer, and the persisted run record.

## Failure boundaries

| Boundary | Behaviour |
| --- | --- |
| HTTP validation | `422` envelope, request never reaches controller |
| Authentication | `401`, request dependency stops |
| Authorization | `403`, controller raises `ForbiddenError` |
| Domain rule | Error class controls status/code/message |
| Cache | Fail open to database/model; log and continue |
| Listener | Propagates; no per-listener isolation |
| Job execution | Retry with backoff, then `failed_jobs` |
| Worker timeout | `asyncio.CancelledError`; queue records failure, service may not |
| Unexpected HTTP error | `500`, logs stack trace, generic body |

These boundaries are deliberate starting points, not a claim that every
edge case is hardened. See
[Known limitations](limitations.md).

## Extending the architecture

When adding a feature, preserve the direction of dependencies:

1. Put the contract in `app/contracts` if infrastructure is involved.
2. Put business rules in a service or action.
3. Put SQL in a repository.
4. Put transport details behind a protocol binding.
5. Expose it through a controller, resource, and route.
6. Add a provider only when a new object graph is needed.
7. Run `make architecture` to verify the import contracts.
