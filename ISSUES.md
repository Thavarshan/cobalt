# Cobalt — Cohesiveness & Integration Audit

Read-only audit of `src/cobalt/` (191 files), `tests/`, config YAML,
`Makefile`, CI, Docker, and README. No code was changed during this audit.

**Gates verified locally (all pass):** `lint-imports` (5 contracts kept,
13 ignored edges), Ruff check + format, Mypy strict, Pyright strict,
Deptry, Interrogate (100% docstrings), 408 tests collect. The gaps below
are therefore *not* lint failures — they're seams the current gates
don't cover.

---

## Overall verdict

The skeleton is unusually disciplined: one config loader, one error
pipeline, contracts mostly bound exactly once, no scope violations,
event map matches the README table exactly. The incohesion is
concentrated in **cross-layer contracts that exist on paper but are
only partially honoured**: transaction boundaries, async-work state
(run record vs. job row), cache-based revocation, and config defaults
restated in 3–5 places. Several "documented behaviours" (synchronous
422 for unknown models, `make ci` ≡ CI, `config()` helper, savepoint
"commits") don't match the code.

### What's genuinely cohesive (keep)

- Providers: all 11 registered exactly once; 15/17 contracts have a
  single consistent alias binding; APP/REQUEST scopes are correct
  everywhere (incl. per-job request scope in the worker).
- Config plumbing: single loader (`config/__init__.py:121`), no stray
  `os.environ` reads in `src/`; `.env.example` ↔ YAML placeholder var
  sets match exactly (41 vars).
- Errors: single handler, domain errors self-declare status/code,
  envelope `{code, message, errors?}` matches README.
- Events↔listeners: all 5 events both dispatched and registered; mail
  listeners truly enqueue rather than send inline.
- Cache fail-open discipline at all four call sites;
  `user_cache_key` is a single shared builder for reader +
  invalidators.

---

## High-severity findings

### H1. Async workflow state can diverge permanently from reality

Three mutually reinforcing defects:

- **`retry_after` (90s) < `RunWorkflowJob.timeout` (120s)** —
  `config/queue.yaml` vs `app/jobs/run_workflow.py:29`. A legally
  running job looks stale at 90s and gets re-reserved by another
  worker → duplicate LLM execution (and double billing). No heartbeat
  exists.
- **Timeouts strand runs at `running` forever.** Worker timeout
  raises `asyncio.CancelledError`, which is not `Exception`, so
  `WorkflowService` never writes `failed` (`services/workflow.py:93`);
  final attempt goes to `failed_jobs` but `workflow_runs` is never
  updated.
- **No transition guard or idempotency.** `run()` unconditionally
  re-executes any status; no idempotency key on
  `POST /v1/workflows/runs`. Retries of a *completed* run re-bill the
  provider; a completed run can also keep a stale `error` from a
  previous attempt (never cleared on success).

### H2. Transaction semantics are implicit, double-layered, and misdocumented

`repositories/repository.py:51-56` uses a SAVEPOINT whenever a
transaction is already open — which is *almost always*, since any
prior read autobegins one on the request session. So "writes commit"
(README:435) really means "release a savepoint; the session provider
commits later at request exit." Events are dispatched after `save()`
but **before** that commit, and `SyncEventDispatcher` runs listeners
sequentially with no per-listener isolation
(`events/dispatcher.py:46`) — a failing notify/broadcast listener
500s the request after the mutation. Worse, the atomicity is
accidental: if a service is called without a preceding read
(console, tests, future callers), its transaction commits *before*
dispatch, so a dispatch failure leaves a committed user + 500. Same
shape in `RunWorkflowAction`: `runs.add()` then `jobs.dispatch()` —
a crash between them orphans a `queued` run forever. There is no
after-commit/outbox hook anywhere, and `rate_limit.py:61` calls a
full `session.rollback()` that contradicts the savepoint model.

### H3. Unknown-model 422 is unreachable synchronously (documented behaviour is false)

`RunWorkflowRequest` only bounds length; `RunWorkflowAction`
persists + dispatches without catalog validation.
`InvalidModelError` fires only in the worker factory, then the
deterministic error is **retried `tries=2` with backoff** before
landing in `failed_jobs`. Client gets `202` for a doomed run.
README:322 ("rejected with 422") describes the exception type, not
API behaviour. Related: `models.yaml` `provider`/`name` are dead
data — the factory always builds `ChatOpenAI`, so a non-OpenAI
catalog entry would silently be sent to the OpenAI endpoint.

### H4. Token revocation is fail-open on cache-eviction failure; password hash sits in Redis

Logout/password-change/delete bump `token_version` and evict the
cached user — but `_invalidate` swallows eviction errors by design
(`services/user.py:219-234`), and `user_from_token` validates
against the *cached* snapshot first (`services/auth.py:123-127`). If
Redis is down during eviction, a **revoked/deleted user's token
stays valid up to the 60s TTL**. The cached snapshot also stores the
bcrypt password hash in plaintext JSON in shared Redis
(`auth.py:194-199`) — credential material cached for zero benefit,
since auth never verifies passwords from cache.

### H5. Cross-user AI cache sharing

Chat cache key is `chat:{model}:{sha256(prompt)}`
(`ai/cached_chat_model.py:80`) — no user namespace. User B gets user
A's completion (including any PII in the prompt) for up to `ai_ttl`
(3600s). The key also ignores temperature/base-URL/provider, so
config changes keep serving stale completions. README documents the
sharing as intended; it is nonetheless a cross-tenant information
channel.

### H6. The "unit" test suite is integration tests in disguise; migrations are bypassed

`tests/conftest.py:112-135` builds schema via `create_all` (not
Alembic) and truncates before every test; "unit" tests use real
repositories against live Postgres (CI even provisions Postgres for
the unit job). Consequences: model↔migration drift is invisible to
the suite — and real drift exists (`users.email`: model =
UniqueConstraint+index, migration = unique index only; Python-side
defaults vs no `server_default`; `alembic check` doesn't compare
server defaults). Model registration must be hand-maintained in
three places (`models/__init__.py`, `migrations/env.py`,
`tests/conftest.py`).

### H7. `make ci` ≠ CI, despite docs claiming equivalence

README:569/CONTRIBUTING:25 say "run the same verification locally
with `make ci`." Reality: `make check` omits
migrations/`alembic check`, lock-check, workflows-check,
docker-check, and the wheel-install smoke test; CI conversely never
runs the pre-commit hooks. The pre-commit ruff `--fix` can also
silently rewrite what CI would reject.

### H8. Alembic (and `.env` discovery) break from an installed wheel

`_find_alembic_ini()` searches upward for `alembic.ini`, which the
hatch wheel doesn't package (its docstring admits installed paths
"never reach one"); Docker works only because the Dockerfile copies
it manually. The clean-wheel CI job only checks import + `--help`,
never `cobalt migrate`, so it ships undetected. Same root cause:
`PROJECT_ROOT = CONFIG_DIR.parents[2]` is repo-relative in
src-layout but site-packages-relative when installed.

### H9. Custom `Config` never reaches the container or logging

`Application.configure(config)` stores it but `create()` calls
`create_container()` without it (`bootstrap/app.py:141`); the
container re-loads config itself and logging configures from a
*third* fresh load. Masked today by the `lru_cache` on
`load_config()`, but an injected config silently diverges between
the FastAPI app, DI graph, and logging.

---

## Medium-severity findings

### Layering / DI

- The `services ↔ ai` cycle is waived, not resolved
  (`pyproject.toml:329-330`): runtime edge
  `services/workflow.py:18 → ai.graph`, type-only reverse
  `ai/factory.py:21 → services.model_catalog`. Benign today, but one
  runtime import in `factory.py` away from a real cycle; also pulls
  the whole LangChain stack into any `services.workflow` consumer.
- 11 of 13 import-linter ignores are contracts leaking concrete types
  (`models.user`, `events.event`, `jobs.job`, …) — contracts return
  ORM models directly. The acyclic contract passes only via the
  ignore list.
- Policies bypass DI entirely: hand-instantiated in controllers
  (`user.py:32`, `workflow.py:36`), dispatched via unguarded
  `getattr` on an `Any`-typed policy
  (`concerns/authorizes_requests.py`). `Auth`/`ModelController`
  inherit the trait but never set `policy` — a future `authorize()`
  there is a 500.
- `ModelCatalog` (concrete, no contract) is imported by the HTTP
  layer; actions have no contracts at all and 3 of 5 are pure
  pass-throughs; several endpoints bypass actions (`me`, `logout`,
  `models`, `users.index/show`, `workflows.show` — the last
  hand-maps fields instead of using a resource). `update`/`destroy`
  double-fetch (controller authorizes, service re-loads — TOCTOU
  window).
- `LoggingServiceProvider` is registered but provides nothing
  (imperative `configure()` only) — a dead registration. `ChatModel`
  and `EventListener` are exported contracts with no DI binding,
  undocumented as structural.

### HTTP / auth

- 404-before-403 leaks existence of other users' records/runs.
- All framework `HTTPException`s collapse to `code="http_error"`
  (routing 404, ForceJson 406/415, health 503 indistinguishable);
  `errors` populated inconsistently (field-specific
  `EmailAlreadyRegisteredError`/`InvalidModelError` carry no
  `errors`).
- Success envelopes inconsistent: lists wrapped `{data:[…]}`,
  singles bare, workflow create returns only `{run_id}` with other
  fields null; ids named `id` vs `run_id`.
- Requests don't set `extra="forbid"` (unknown fields silently
  ignored); empty `{}` update is valid yet fires `UserUpdated` +
  mail + cache invalidation; no-op updates dispatch events.
- Middleware: health probes aren't in `ForceJson` ignore paths
  (browser `Accept` → 406, no probe timeout); throttle has no
  `Retry-After`, is proxy-unaware (raw `client_ip`), and the one
  mixed route runs throttle *before* authenticate (counts
  unauthenticated hits) contrary to the docstring example.
  `authenticate` returns `None` and smuggles the user via
  `request.state` + a parallel Dishka provider — a controller
  injecting `User` without the middleware would silently auth
  anyway.
- Missing JWT secret fails lazily as a generic 500 on first
  request, not at startup/health; unknown `AUTH_GUARD` silently
  falls back to hardcoded defaults.
- Auth fires only via `AuthService` wrappers — direct
  `UserManager.authenticate/revoke_tokens` callers get no
  `UserAuthenticated/UserLoggedOut` events.

### Queue / events / transports

- Poison jobs (validation/DI errors) retry like transient failures,
  burning all tries before `failed_jobs`.
- Worker fragility: DB errors in `_consume`/`complete`/`release`
  kill tasks and `gather` tears down all workers; cancellation on
  shutdown strands reservations until `retry_after`.
- `failed_jobs` is write-only: no retry/forget command, row lacks
  `max_attempts`/`backoff`/job id so faithful requeue is
  impossible; `queue:clear` ignores failed jobs; console exposes
  none of the queue-scoped args the queue supports.
- `jobs/registry.py` is importlib convention, not an allowlist —
  any importable `Job` subclass (incl. test jobs) can be enqueued
  by anyone who can write a `jobs` row, resolved with full DI.
  Payload has `extra="forbid"` and no version field, so schema
  evolution breaks in-flight jobs.
- Queue names (`mail`, `ai`) are hardcoded on job classes, declared
  nowhere; default worker pools all queues, so 120s AI jobs
  head-of-line-block mail.
- Transports are half-integrated: mail driver anything ≠ `log`
  silently means Resend (typos included), and the default empty-key
  Resend config fails every mail job on a fresh install;
  `Notifier`/`Broadcaster` providers hardcode log stubs with **no
  config selection at all** — a real transport today would run
  synchronously in the request path (see H2). `Broadcaster`
  contract takes the domain `Event` while `Notifier`/`Mailer` take
  DTOs.
- `--once` with concurrency 4 processes up to 4 jobs.

### AI / cache

- Checkpointing is wired but purposeless: fresh random `thread_id`
  per run (unrelated to `run_id`), graph compiled fresh and invoked
  once, so checkpoints are never read — Postgres mode accumulates
  orphans, memory mode grows unboundedly. Any typo in
  `AI_CHECKPOINT` silently falls back to memory.
- `backoff=(10, 60)` with `tries=2` means the 60s entry is dead;
  observers see runs flip `failed → running`.
- Job payload duplicates the DB record (prompt/model/user_id) with
  no reconciliation; `user_id` in the job is carried but never used
  — a replayed stale payload executes a different prompt than
  `show` displays.
- Resolved default model never persisted — `GET` reports
  `model: null` for default-model runs.
- Cache details: malformed cached timestamp crashes auth with 500
  (outside the guarded JSON parse) despite the fail-open contract;
  `_store_user` can resurrect a pre-update snapshot (race);
  `MemoryCache` unbounded; silent driver fallbacks
  (`cache.default` typo → Redis); tests hit real Redis (DB 0) via
  the `application` fixture — passing only because every call site
  fails open — while integration cache tests hardcode DB 15.
- No startup validation of AI settings: `AI_TEMPERATURE=abc` or
  empty `OPENAI_API_KEY` fail late, mid-job, retried.

### Config / DB / console / docs

- Enum-like selectors all fail silently to a default (cache
  driver, mail driver, checkpoint, guard); unknown
  `database.default` crashes obscurely.
  `Config.get_bool("false")` on a hand-built config returns `True`.
- `workflow_runs.user_id` has **no FK**; there are zero
  `relationship`/`ForeignKey` in `src/` — deleting a user orphans
  runs.
- `serve`/`queue:work` bypass the `COMMANDS` registry
  (special-cased in `__main__.py`); bare subparsers have no help;
  no-command exits 0; `migrate-current/history/migration` bypass
  the CLI via raw `alembic` in the Makefile.
- Docs drift: README contracts table omits bound
  `Cache`/`RateLimiter`/`WorkflowRunner`; policies section omits
  `WorkflowRunPolicy`; env prose omits
  `AI_*/OPENAI_*/CACHE_*/REDIS_*/GC_*/JWT_*`; the documented
  `config()` helper is never used in `src/`; README omits 18
  Makefile targets; static gates run 3.12-only despite 3.12–3.14
  claims.
- `faker` is a **runtime** dependency used only by
  factories/seeders — dev code ships in the production wheel.

### Dead/orphaned surface (ambiguous intent)

- `support/helpers.py` (all), `support/attempt.py`,
  `concurrent_map`, `parallel_map`, and free `hashing` functions
  have **zero production imports** — reached only by their unit
  tests and README examples. Either an intended library surface
  (undocumented as such) or dead code; Vulture-min-80 doesn't flag
  them because tests import them.
- `DatabaseQueue.discard()` unused outside tests;
  `jobs/__init__` omits `registry.resolve_job`; barrel
  `__init__.py` richness is inconsistent (`contracts`/`providers`
  re-export everything, `services`/`actions`/`support`/`http`
  re-export nothing — ~100 deep imports bypass existing barrels).

### Docker-specific (verified by reading compose)

- `docker-compose.yml` sets
  `REDIS_URL: ${REDIS_URL:-redis://redis:6379/0}` — but the README
  flow (`cp .env.example .env`) puts
  `REDIS_URL=redis://127.0.0.1:6379/0` in `.env`, which Compose
  interpolation prefers over the default. The container would then
  try Redis on its own loopback (cache fails open, so it degrades
  silently rather than crashing). Note `DB_HOST: db` is hardcoded
  correctly; Redis was not given the same treatment.

---

## Root-cause themes

1. **State lives in two places** — workflow run rows vs. job rows,
   cached user vs. DB user, YAML defaults vs. code fallbacks vs.
   `.env.example` vs. compose. Every high-severity item is a
   divergence between a pair.
2. **Layers exist but are applied unevenly** — actions/policies/
   contracts cover some endpoints and not others; the import-linter
   forbids only a few edges, so the rest is convention.
3. **Silent fallbacks everywhere a selector exists** (drivers,
   guards, checkpoint, mailer) — typos degrade instead of failing
   at startup.
4. **Gates mirror the code's assumptions** — tests build schema
   from models (not migrations), wheel smoke never runs migrations,
   `make ci` isn't CI. The drift the gates can't see is exactly
   the drift that exists.

## Suggested remediation order (not implemented)

1. Queue/run coherence: align `retry_after > timeout` (or
   heartbeat), catch `CancelledError` → `failed`, transition guard
   + stale-`error` clearing, synchronous model validation at the
   HTTP edge.
2. Transaction contract: decide savepoint-vs-commit semantics, add
   after-commit dispatch (or document + enforce the read-first
   precondition), isolate listener failures.
3. Auth cache: stop caching the password hash; make eviction
   failure fail-closed for revocation (or check version against DB
   when eviction failed); fix the unguarded timestamp parse.
4. Startup validation for selectors/secrets (`cache.default`,
   `mail.default`, `ai.checkpoint`, guard, JWT secret) — fail fast
   instead of silent fallback.
5. Test/CI honesty: run migrations (not `create_all`) in at least
   one suite path; make `make ci` actually include
   migrations/lock/docker/wheel checks or rename the claim; add
   `cobalt migrate` to the wheel smoke test; package `alembic.ini`
   or embed its config.
6. Single-source the duplicated defaults (YAML only, code reads
   with no literal fallbacks), fix the compose `REDIS_URL`
   override, then the long tail: FK on `workflow_runs.user_id`,
   `failed_jobs` retry surface, `extra="forbid"` on requests,
   consistent envelopes, and a decision on the orphaned
   `support/` helpers (promote to a documented library surface or
   remove).
