# Known limitations

Cobalt is alpha software. This page records behaviour that is easy to
misread, especially where the implementation is less strict than the
happy-path documentation suggests. Treat it as a map of seams, not a
guarantee that every item will remain unchanged.

## Workflow runs and queue

### Unknown models are accepted, then fail

`POST /v1/workflows/runs` validates only field lengths. The model catalog
is checked in the worker factory. An unknown `model` returns `202`, then
the first worker attempt marks the run `failed` with `InvalidModelError`
and re-raises. With `RunWorkflowJob.tries = 2`, the queue retries it once
before the job lands in `failed_jobs`; the run is already `failed` either
way.

### The default model is not persisted

When a run omits `model`, the `workflow_runs.model` column stays `null`
even though the worker uses `models.default`. The API therefore cannot
report which concrete model answered a default run.

### A long run can be reserved twice

`queue.retry_after` defaults to **90 seconds**, while `RunWorkflowJob`
has a **120-second** timeout. A worker that is still executing after 90
seconds looks stale, so another worker can reserve the same job. That can
duplicate the model call and billing. Keep `retry_after` above the longest
job timeout or add heartbeats.

### Timeouts can strand a run at `running`

The worker wraps a job in `asyncio.timeout`. On timeout,
`asyncio.CancelledError` is raised, which is not an `Exception`.
`WorkflowService.run` catches `Exception`, so it does not persist
`status = "failed"`. The queue records the attempt, but the run row can
remain `running`.

### Retries and state transitions are not guarded

`WorkflowService.run` does not check the current status before executing.
A retry can move a run from `failed` back to `running`, and a completed
run can be executed again if a job is replayed. The service does not clear
a stale `error` on a later success. There is no idempotency key on run
creation.

### The run row and job row can diverge

`RunWorkflowAction` inserts the run and dispatches the job in sequence.
If the process dies between the two operations, a `queued` run can exist
without a job. There is no outbox, reconciliation loop, or transition
audit.

## Events and transactions

### Events run before the request commit

Services persist (flush), dispatch, and return. The request-scoped session
commits when the scope closes, after the response is produced. Listeners
therefore observe changes that are not yet committed.

Executor paths differ: a console command or job that invokes a service
without a pre-existing transaction may commit a repository write before
dispatch. The ordering is implicit rather than enforced.

### Listener failures affect the caller

`SyncEventDispatcher` calls listeners sequentially with no isolation. A
notification or broadcast failure propagates through the service and
fails the request. Mail listeners are safe because they only enqueue jobs;
the other listeners run inline.

### Repository transactions are savepoints in practice

`Repository.transaction()` opens a transaction only when the session has
none. Most request flows have already begun one through a read, so writes
use a `SAVEPOINT` and the outer session provider commits later. The
`transaction()` context manager is not a top-level commit boundary.

### Rate limiting can reset the whole session

`SqlRateLimitRepository.hit` calls `session.rollback()` when it loses an
insert race. That rolls back the session transaction, not just the
savepoint. It is a rare race, but it can discard other staged work in the
same request.

## Authentication and cache

### Revocation can lag when the cache fails

Logout, password changes, and deletes increment `token_version` and try to
evict the cached user. Eviction failures are logged and swallowed by
design. If Redis is unavailable, `user_from_token` can keep accepting the
cached snapshot until `cache.user_ttl` expires (default 60 seconds).

### The user cache contains the password hash

The snapshot stored in Redis includes `password`. Authentication never
verifies a password from the cache, so this is unnecessary credential
material. Restrict Redis access and consider trimming the snapshot.

### Chat completions are shared globally

The chat cache key is `chat:<model>:<sha256(prompt)>`. It does not include
the user, temperature, base URL, or provider. Identical prompts receive
the same response for every user until `cache.ai_ttl` expires, and
configuration changes do not invalidate old entries. This is a
cross-tenant information channel for sensitive prompts.

### Cached timestamps can fail after the guarded parse

`AuthService._cached_user` guards the JSON parse and required fields, but
the `created_at`/`updated_at` `fromisoformat` conversion is outside that
guard. A malformed timestamp in a cached payload can raise a `500`
instead of failing open to the database.

## HTTP behaviour

### 404 before 403 leaks record existence

User and workflow controllers load the record first, then authorize. A
missing id returns `404`; another user's id returns `403`. If existence
must not leak, authorize without revealing which case occurred.

### Unknown fields are ignored

Request models do not set `extra="forbid"`. Extra JSON properties are
silently dropped. An empty `{}` update is valid and still fires
`UserUpdated`, queues mail, notifies, broadcasts, and invalidates the
cache.

### Health routes are not exempt from JSON enforcement

`/health` and `/up` are not in `http.json.ignore_paths`. A probe that
sends `Accept: text/html` receives `406` before the handler runs.

### Throttling is proxy-unaware

The key uses `request.scope["client"][0]` directly. Behind a reverse proxy,
all clients may share the proxy address. There is no `Retry-After` header.
On `POST /v1/workflows/runs`, `throttle` is declared before
`authenticate`, so unauthenticated attempts count against the limit.

### Framework errors share a code

Routing `404`, negotiation `406`, media-type `415`, and health `503` all
use `code: "http_error"`. Distinguish them by status. Some domain errors
do not populate `errors` even when a field is implicated.

## Database

### No foreign key from runs to users

`workflow_runs.user_id` is indexed but has no foreign key. Deleting a user
does not delete or anonymize their runs. There are no ORM relationships in
the codebase.

### Tests do not exercise migrations

The suite creates schema from model metadata with `create_all`, then
truncates. Alembic revisions are tested separately, but model/migration
drift is not caught by the integration suite.

### Failed jobs are write-only

`failed_jobs` records the failure but has no retry, forget, or replay
command. The row does not store `max_attempts`/`backoff`, so faithful
requeue requires reconstruction from the job class.

### Migration discovery assumes a source tree

`cobalt migrate` searches upward for `alembic.ini`. The wheel does not
package that file, so an installed package needs the file in the working
tree or next to the installation.

## Configuration

### Selectors fail silently

`cache.default`, `mail.default`, and `ai.checkpoint` choose a fallback for
unrecognised values. A typo does not fail startup; it changes behaviour
quietly. The same is true for an unknown `auth.default`, which uses
guard defaults.

### Injected configuration is not propagated

`Application.configure(config)` stores the object on the FastAPI app, but
`create()` builds the container without passing it. Providers call
`load_config()` themselves, and logging configures from another load. The
`lru_cache` usually hides this; a hand-built `Config` can diverge between
the app, DI graph, and logging.

### Secrets fail late

A missing `APP_KEY`/`JWT_SECRET` raises when the JWT service is first
constructed, not at startup. An empty OpenAI key fails inside the worker
after a run has been accepted.

## Queue and security

### The job resolver trusts stored paths

`resolve_job` imports `module:qualname` with `importlib` and checks that
the target is a `Job` subclass. Anyone who can write to `jobs` can cause
an import and execute a job with full dependency injection. Protect the
table.

### Queue names are unvalidated

`mail` and `ai` are class attributes on jobs. Nothing checks that a
worker's `--queue` matches a known name; a typo simply polls an empty
queue.

### `--once` can process several jobs

`--once` applies per worker task. With concurrency 4, a one-shot run can
process up to four jobs.

### Mail defaults fail on a fresh install

The default transport is Resend with an empty API key. Queued account
emails fail with `RuntimeError`, are retried, and land in `failed_jobs`.
Set `RESEND_API_KEY` or `MAIL_MAILER=log`.

## Docker and tooling

### Compose Redis URL

`.env.example` sets `REDIS_URL=redis://127.0.0.1:6379/0`. Compose
interpolation reads `.env`, so the app container receives loopback instead
of the `redis` service unless you override it. Caching fails open, so the
misconfiguration is silent.

### `make ci` is not identical to CI

`make ci` runs `check`, security, and pre-commit hooks. CI additionally
runs migration validation, lockfile checks, workflow policy, Docker smoke
tests, and a clean-wheel install. Use CI output as the source of truth.

## Documentation

This site is built with Zensical from `docs/`. The `make docs-build` target
runs in strict mode, so a broken navigation target fails the build. The
site is not yet part of the CI pipeline; run it locally before publishing.
