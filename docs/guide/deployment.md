# Deployment

Cobalt is a standard ASGI application plus a separate queue worker. The
repository includes a Docker image and a Compose stack for Postgres,
Redis, and the app.

## Container image

`Dockerfile` uses a two-stage build:

1. `uv` installs the locked production dependencies into `/app/.venv`.
2. A slim Python 3.12 image copies the virtual environment, source,
   `alembic.ini`, and metadata.

The default command is:

```bash
cobalt serve --host 0.0.0.0 --port 8000
```

The image does not run migrations automatically; Compose overrides the
command for that.

## Compose stack

```bash
cp .env.example .env
# Edit APP_KEY, secrets, and Redis/DB settings.
docker compose up --build
```

Services:

| Service | Image | Purpose |
| --- | --- | --- |
| `db` | `postgres:17-alpine` | Application database |
| `redis` | `redis:7-alpine` | Shared cache |
| `app` | Local build | Migrations, then HTTP server |

The app waits for healthy Postgres and Redis. Its command is:

```bash
cobalt migrate && cobalt serve --host 0.0.0.0 --port 8000
```

!!! warning "Redis URL inside Compose"
    `.env.example` sets `REDIS_URL=redis://127.0.0.1:6379/0` for local
    use. Compose interpolation reads `.env`, so a container will also
    receive `127.0.0.1` unless you override it. Set
    `REDIS_URL=redis://redis:6379/0` in `.env` for the Compose network,
    or pass it explicitly in the service environment. The cache fails
    open, so a misconfigured URL degrades silently rather than crashing.

## Run the worker

The Compose app service is only the web process. Run at least one worker
in production:

```bash
docker compose run --rm app cobalt queue:work
```

Or add a dedicated service with the same image and environment.

Recommended split when AI jobs are slow:

```bash
cobalt queue:work --queue mail --concurrency 4
cobalt queue:work --queue ai --concurrency 2
```

Each process opens its own database engine and Redis client.

## Production checklist

### Secrets and settings

- Generate a stable `APP_KEY` (`make key-generate`) and keep it secret.
- Set `JWT_SECRET` if you want a signing secret independent of `APP_KEY`.
- Set `APP_ENV=production` and `APP_DEBUG=false`.
- Set `LOG_LEVEL=INFO` and `LOG_JSON=true` for structured logs.
- Set `CACHE_DRIVER=redis` and a reachable `REDIS_URL`.
- Set `OPENAI_API_KEY` before accepting workflow requests.
- Set `RESEND_API_KEY` or switch `MAIL_MAILER=log` intentionally.
- Configure `CORS` origins in `http.yaml` instead of `*` for a browser
  client.

### Database

- Use a managed or backed-up PostgreSQL instance.
- Run `cobalt migrate` as a release step, not from every web replica.
- Keep `DB_POOL_SIZE` and `DB_MAX_OVERFLOW` within the database's
  connection budget across web and worker processes.
- Restrict access to `jobs`, `failed_jobs`, and `workflow_runs`; job
  payloads are trusted by the worker's import-based resolver.

### Queue

- Run workers as supervised, restartable processes.
- Keep `QUEUE_RETRY_AFTER` above the longest job timeout. The default `90`
  seconds is lower than the AI job's 120-second timeout, which can cause a
  second worker to reserve a still-running job.
- Monitor `failed_jobs` and worker logs.
- Give mail and AI queues separate worker pools if latency matters.
- Allow workers to finish or fail in-flight jobs before termination. A
  hard stop leaves reservations until `retry_after`.

### AI

- `AI_CHECKPOINT=memory` is fine for a single short-lived process.
  `postgres` persists checkpoints but the current graph does not resume
  them, so rows accumulate.
- Cached completions are shared across users and ignore sampling
  settings. Review the privacy implications before enabling caching with
  sensitive prompts.
- Set `AI_TEMPERATURE` to a numeric value; invalid values fail when the
  model is constructed, inside the worker.

### HTTP

- Terminate TLS at a reverse proxy or load balancer.
- Proxy `GET /health` (or `/up`) for readiness. Do not send
  `Accept: text/html`; health routes are not exempt from JSON
  enforcement.
- Add request IDs and access logs at the proxy if you need them; the
  built-in request logger records method, path, status, and duration.
- The throttle uses the raw client address and DB-backed fixed windows.
  Behind a proxy, all clients may share the proxy address unless the proxy
  rewrites the connection address.

## Scaling

- The web tier is stateless apart from the shared database and cache. Add
  replicas behind a load balancer.
- Workers scale independently by queue.
- Postgres is the queue bottleneck under high dispatch rates; monitor
  locks and index health on `jobs`.
- Redis is an optimization. The application continues without it, but
  user and chat cache hit rates drop and invalidations become
  best-effort.

## Observability

Structured logs are emitted through `structlog`. Key events include:

| Event | Meaning |
| --- | --- |
| `request` | Completed HTTP request |
| `slow_request` | Request exceeded the profiling threshold |
| `request_rejected` / `request_failed` | Error handling |
| `job_dispatched` | Job persisted |
| `job_processed` | Job completed |
| `job_released` | Job scheduled for retry |
| `job_failed` | Job exhausted attempts |
| `workflow_completed` | AI response produced |
| `mail_sent` | Mail delivered or logged |
| `notification_sent` | Notification delivered or logged |
| `event_broadcast` | Broadcast emitted |
| `garbage_collected` | Worker GC ran |

The `Server-Timing` response header exposes request duration to browsers
and proxies.

## Backups and recovery

- Back up Postgres on a schedule. The `jobs` and `workflow_runs` tables
  contain application state that is not reproducible.
- A job that fails permanently is retained in `failed_jobs` but has no
  built-in replay command. Reconstruct and re-dispatch it from an action
  or script if needed.
- Deleting a user does not remove their workflow runs; clean them up
  explicitly if required by your retention policy.
