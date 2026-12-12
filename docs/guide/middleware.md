# Middleware

Cobalt has two middleware mechanisms:

- **Global middleware** wraps the ASGI application and runs for every
  request.
- **Per-route middleware** is registered as a FastAPI dependency on a
  specific route and participates in dependency injection.

## Global stack

`default_middleware()` returns, in registration order:

```python
(
    ForceJsonMiddleware,
    RequestLogMiddleware,
    ProfilingMiddleware,
    CorsMiddleware,
)
```

FastAPI/Starlette applies the last registered middleware outermost, so
the request flow is:

```text
CorsMiddleware
  └─ ProfilingMiddleware
      └─ RequestLogMiddleware
          └─ ForceJsonMiddleware
              └─ router / route dependencies / controller
```

`create_app()` registers the stack with
`.with_middleware(*default_middleware())`.

### CORS

`CorsMiddleware` wraps Starlette's `CORSMiddleware` and reads options from
`http.cors` on first use:

```yaml
cors:
  allow_origins: ["*"]
  allow_methods: ["*"]
  allow_headers: ["*"]
  expose_headers: []
  allow_credentials: false
  max_age: 600
```

Options are read from `scope["app"].state.config`, so changing the YAML
and restarting is enough. Non-HTTP scopes pass through unchanged.

### Profiling

`ProfilingMiddleware` measures the request and adds a `Server-Timing`
header:

```http
Server-Timing: app;dur=12.34
```

It also logs `slow_request` when the duration reaches
`http.profiling.slow_request_ms` (default 500 ms). Set
`http.profiling.enabled` to `false` to suppress the header; the slow
request log still runs. The header name is configurable with
`http.profiling.header`.

### Request logging

`RequestLogMiddleware` logs one `request` event after the response is
produced:

```json
{
  "event": "request",
  "method": "GET",
  "path": "/v1/me",
  "status": 200,
  "duration_ms": 4.21
}
```

It logs completed responses; it does not log an exception that escapes
the stack before a response exists.

### JSON enforcement

`ForceJsonMiddleware` rejects two classes of requests with the standard
error envelope:

| Condition | Status | Message |
| --- | --- | --- |
| `Accept` does not allow JSON | `406` | `Not Acceptable. Only application/json responses are supported.` |
| Body without a JSON `Content-Type` | `415` | `Unsupported Media Type. Content-Type must be application/json.` |

`OPTIONS` requests and paths under `http.json.ignore_paths` are exempt.
The default ignore list is `/docs`, `/redoc`, and `/openapi.json`.

A missing `Accept` header is allowed. `*/*`, `application/*`, and any
`+json` media type are accepted. A body is detected from
`Content-Length` (non-zero) or `Transfer-Encoding`.

## Per-route middleware

Routes attach middleware with `.middleware(...)` in the route file:

```python
routes.get("/me", (AuthController, "me")).middleware(authenticate)
routes.post(
    "/workflows/runs",
    (WorkflowController, "store"),
).middleware(throttle, authenticate)
```

The callables are registered as FastAPI dependencies. They can:

- raise a domain error to stop the request;
- read `request.app.state.config`;
- resolve services from `request.state.dishka_container`;
- cache values on `request.state` for later dependencies.

### authenticate

```python
async def authenticate(request: Request) -> None:
    auth = await request.state.dishka_container.get(Authenticator)
    await resolve_user(request, auth)
```

It requires a valid bearer token and resolves the user once per request.
See [Authentication](authentication.md).

### throttle

```python
key = f"{client_ip}:{request.method}:{request.url.path}"
allowed = await limiter.hit(
    key,
    config.get_int("http.throttle.max_attempts", 5),
    config.get_float("http.throttle.window_seconds", 60),
)
```

The limiter is a fixed-window counter stored in the `rate_limits` table,
so limits are shared across web processes. Exceeding the limit raises
`TooManyRequestsError` (`429`, code `too_many_requests`). The key uses the
raw client address, method, and path. There is no `Retry-After` header and
no proxy-header awareness.

The counter is declared per route. `POST /v1/register`, `POST /v1/login`,
and `POST /v1/workflows/runs` each have independent windows.

## Writing global middleware

A global middleware can be a Starlette `BaseHTTPMiddleware` subclass:

```python
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request


class RequestIdMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        request.state.request_id = request.headers.get("x-request-id", "")
        return await call_next(request)
```

Register it when building the application:

```python
app = (
    Application.configure()
    .with_routing(api=api_router(), health=("/health", "/up"))
    .with_middleware(
        ForceJsonMiddleware,
        RequestLogMiddleware,
        ProfilingMiddleware,
        CorsMiddleware,
        RequestIdMiddleware,
    )
    .with_exceptions(default_exception_handlers())
    .create()
)
```

The last class in the list is outermost. Add middleware in the order you
want it to observe requests; remember that the JSON and authentication
layers may reject a request before your code sees the route.

For ASGI-level middleware, pass a class that accepts `(app, scope,
receive, send)` — `CorsMiddleware` is a minimal example.
