# Configuration reference

Configuration is loaded once per process from
`src/cobalt/config/*.yaml`, with `${VAR}` placeholders resolved from the
environment. A project-root `.env` file is loaded first without overriding
existing process variables.

## `app.yaml`

| Key | Environment | Default | Description |
| --- | --- | --- | --- |
| `app.name` | `APP_NAME` | `Cobalt` | FastAPI title and console label |
| `app.env` | `APP_ENV` | `local` | Environment label |
| `app.debug` | `APP_DEBUG` | `false` | FastAPI debug mode |
| `app.key` | `APP_KEY` | empty | Application key; JWT fallback secret |

## `auth.yaml`

| Key | Environment | Default | Description |
| --- | --- | --- | --- |
| `auth.default` | `AUTH_GUARD` | `api` | Active guard name |
| `auth.guards.api.secret` | `JWT_SECRET` | empty | JWT signing secret; falls back to `app.key` |
| `auth.guards.api.algorithm` | `JWT_ALGORITHM` | `HS256` | JWT signing algorithm |
| `auth.guards.api.ttl` | `JWT_TTL` | `3600` | Token lifetime in seconds |
| `auth.guards.api.issuer` | `JWT_ISSUER` | `cobalt` | Required `iss` claim |

## `cache.yaml`

| Key | Environment | Default | Description |
| --- | --- | --- | --- |
| `cache.default` | `CACHE_DRIVER` | `redis` | `redis`, `memory`, or a fallback to Redis |
| `cache.prefix` | — | `cobalt` | Redis key prefix |
| `cache.user_ttl` | — | `60` | Seconds a resolved user snapshot is cached |
| `cache.ai_ttl` | — | `3600` | Seconds a chat completion is cached |
| `cache.redis.url` | `REDIS_URL` | `redis://127.0.0.1:6379/0` | Redis connection URL |

## `database.yaml`

| Key | Environment | Default | Description |
| --- | --- | --- | --- |
| `database.default` | `DB_CONNECTION` | `postgres` | Connection name |
| `database.echo` | `DB_ECHO` | `false` | Log SQL statements |
| `database.connections.postgres.driver` | `DB_DRIVER` | `postgresql+psycopg` | SQLAlchemy driver |
| `database.connections.postgres.host` | `DB_HOST` | `127.0.0.1` | Database host |
| `database.connections.postgres.port` | `DB_PORT` | `5432` | Database port |
| `database.connections.postgres.database` | `DB_DATABASE` | `cobalt` | Database name |
| `database.connections.postgres.username` | `DB_USERNAME` | `postgres` | Database user |
| `database.connections.postgres.password` | `DB_PASSWORD` | empty | Database password |
| `database.connections.postgres.pool_size` | `DB_POOL_SIZE` | `10` | SQLAlchemy pool size |
| `database.connections.postgres.max_overflow` | `DB_MAX_OVERFLOW` | `20` | Pool overflow |

Tests use the same connection with the database name suffixed by `_test`.

## `gc.yaml`

| Key | Environment | Default | Description |
| --- | --- | --- | --- |
| `gc.enabled` | `GC_ENABLED` | `true` | Apply GC configuration |
| `gc.freeze_on_start` | `GC_FREEZE_ON_START` | `true` | Freeze startup objects |
| `gc.threshold0` | `GC_THRESHOLD0` | `700` | Generation 0 threshold |
| `gc.threshold1` | `GC_THRESHOLD1` | `10` | Generation 1 threshold |
| `gc.threshold2` | `GC_THRESHOLD2` | `10` | Generation 2 threshold |

## `http.yaml`

| Key | Default | Description |
| --- | --- | --- |
| `http.cors.allow_origins` | `["*"]` | Allowed origins |
| `http.cors.allow_methods` | `["*"]` | Allowed methods |
| `http.cors.allow_headers` | `["*"]` | Allowed headers |
| `http.cors.expose_headers` | `[]` | Exposed response headers |
| `http.cors.allow_credentials` | `false` | Allow credentials |
| `http.cors.max_age` | `600` | Preflight cache seconds |
| `http.profiling.enabled` | `true` | Add `Server-Timing` |
| `http.profiling.slow_request_ms` | `500` | Slow-request log threshold |
| `http.profiling.header` | `Server-Timing` | Timing header name |
| `http.json.ignore_paths` | `["/docs","/redoc","/openapi.json"]` | Paths exempt from JSON enforcement |
| `http.throttle.max_attempts` | `5` | Requests per fixed window |
| `http.throttle.window_seconds` | `60` | Window length in seconds |

CORS settings are not environment-driven by default; edit the YAML.

## `logging.yaml`

| Key | Environment | Default | Description |
| --- | --- | --- | --- |
| `logging.level` | `LOG_LEVEL` | `INFO` | Standard logging level |
| `logging.json` | `LOG_JSON` | `false` | JSON renderer instead of console |

## `mail.yaml`

| Key | Environment | Default | Description |
| --- | --- | --- | --- |
| `mail.default` | `MAIL_MAILER` | `resend` | `log` or fallback to Resend |
| `mail.from` | `MAIL_FROM` | `Cobalt <noreply@example.com>` | Sender identity |
| `mail.resend.api_key` | `RESEND_API_KEY` | empty | Resend API key |
| `mail.resend.base_url` | `RESEND_BASE_URL` | `https://api.resend.com` | Resend API base URL |

## `models.yaml`

| Key | Default | Description |
| --- | --- | --- |
| `models.default` | `gpt-4o-mini` | Model used when a run omits `model` |
| `models.catalog` | two OpenAI models | List of `{id, name, provider}` entries |

No environment placeholders are used in this file. Edit it to add models.

## `queue.yaml`

| Key | Environment | Default | Description |
| --- | --- | --- | --- |
| `queue.concurrency` | `QUEUE_CONCURRENCY` | `4` | Worker tasks per process |
| `queue.poll_interval` | `QUEUE_POLL_INTERVAL` | `0.5` | Seconds between empty polls |
| `queue.retry_after` | `QUEUE_RETRY_AFTER` | `90` | Seconds before a reservation is stale |
| `queue.gc_every_jobs` | `QUEUE_GC_EVERY_JOBS` | `100` | Jobs between worker GC runs |

## `ai.yaml`

| Key | Environment | Default | Description |
| --- | --- | --- | --- |
| `ai.checkpoint` | `AI_CHECKPOINT` | `memory` | `memory` or `postgres` |
| `ai.openai.api_key` | `OPENAI_API_KEY` | empty | OpenAI API key |
| `ai.openai.base_url` | `OPENAI_BASE_URL` | `https://api.openai.com/v1` | OpenAI-compatible endpoint |
| `ai.openai.temperature` | `AI_TEMPERATURE` | `0` | Sampling temperature |

## Environment variable index

```text
APP_NAME APP_ENV APP_DEBUG APP_KEY
AUTH_GUARD JWT_SECRET JWT_ALGORITHM JWT_TTL JWT_ISSUER
CACHE_DRIVER REDIS_URL
DB_CONNECTION DB_DRIVER DB_HOST DB_PORT DB_DATABASE DB_USERNAME
DB_PASSWORD DB_POOL_SIZE DB_MAX_OVERFLOW DB_ECHO
GC_ENABLED GC_FREEZE_ON_START GC_THRESHOLD0 GC_THRESHOLD1 GC_THRESHOLD2
LOG_LEVEL LOG_JSON
MAIL_MAILER MAIL_FROM RESEND_API_KEY RESEND_BASE_URL
QUEUE_CONCURRENCY QUEUE_POLL_INTERVAL QUEUE_RETRY_AFTER QUEUE_GC_EVERY_JOBS
AI_CHECKPOINT OPENAI_API_KEY OPENAI_BASE_URL AI_TEMPERATURE
```

`.env.example` is the canonical local template. Compose additionally
recognises `APP_PORT` and `REDIS_PORT` for published ports.

## Loading and coercion

- Files are loaded in sorted filename order.
- The file stem becomes the top-level key (`queue.yaml` → `queue`).
- A value that is exactly `${VAR}` or `${VAR:-default}` is coerced to
  `bool`, `None`, `int`, `float`, or left as `str`.
- Inline placeholders are substituted as strings.
- `load_config()` is cached per process. Restart to pick up changes.
- `.env` is not loaded with `override=True`, so real process environment
  variables win over the file.
