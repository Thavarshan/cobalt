# Cobalt

Cobalt is an experimental, high-throughput AI workflow engine built on
FastAPI, Dishka, SQLAlchemy, LangChain, and LangGraph. It ships with the
pieces you expect from a small application framework — versioned HTTP
routes, controllers, validated request payloads, resources, policies,
events, queued jobs, mail, notifications, broadcasting, caching, and
database migrations — arranged in a layered, dependency-injected codebase.

The default application is a working reference implementation. It can
register and authenticate users, manage the authenticated user's profile,
expose an AI model catalog, and run persisted AI workflows on a background
queue worker.

## What is included

- **HTTP API** — versioned `/v1` routes, JSON-only middleware, CORS,
  request logging, profiling, and per-route authentication/throttling.
- **JWT authentication** — stateless bearer tokens with token-version
  revocation, cached user resolution, and a central error envelope.
- **AI workflows** — LangGraph graphs backed by LangChain chat models,
  persisted workflow runs, cached completions, and optional Postgres
  checkpointing.
- **Durable queue** — database-backed jobs with atomic reservation,
  configurable retries/backoff/timeouts, dependency injection, and a
  `failed_jobs` record.
- **Domain events** — immutable events dispatched to mail, notification,
  broadcast, and logging listeners.
- **Transports** — Resend email, logging mail/notification/broadcaster
  implementations, Redis or in-memory caching.
- **Database tooling** — async SQLAlchemy repositories, Alembic
  migrations, factories, and seeders.
- **Quality gates** — strict typing, linting, architecture contracts,
  documentation coverage, security scans, and a 95% branch-coverage gate.

## Documentation map

| Section | Use it for |
| --- | --- |
| [Installation](getting-started/installation.md) | Local prerequisites and setup |
| [Quick start](getting-started/quick-start.md) | Run the API and queue a workflow |
| [Configuration](getting-started/configuration.md) | YAML files, `.env`, and environment overrides |
| [Usage guide](guide/application.md) | Extending the application layer by layer |
| [API reference](api/index.md) | Endpoint contracts, payloads, and errors |
| [Reference](reference/contracts.md) | Contracts, configuration, commands, architecture |

## At a glance

```text
HTTP request
  └─ global middleware (CORS, profiling, logging, JSON enforcement)
      └─ per-route middleware (authenticate, throttle)
          └─ controller
              └─ action
                  └─ service
                      └─ repository ── SQLAlchemy ── Postgres
                          │
                          ├─ events ── listeners ── jobs / mail / notifications
                          └─ cache ── Redis or memory
```

## Status

Cobalt is alpha software. The API and internal contracts may change
between releases. See [Known limitations](reference/limitations.md) for
behaviour that is intentionally documented but not yet hardened.

## License

Cobalt is released under the MIT License.
