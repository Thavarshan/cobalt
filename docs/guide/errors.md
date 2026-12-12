# Validation and errors

Every exception passes through one handler:
`cobalt.app.exceptions.error_handler.ErrorHandler`. Framework errors,
validation failures, domain errors, and unexpected failures all render
the same JSON envelope and are logged once.

## Response envelope

```json
{
  "code": "validation_error",
  "message": "The request payload is invalid.",
  "errors": {
    "email": ["Invalid email address."]
  }
}
```

| Field | Always present | Meaning |
| --- | --- | --- |
| `code` | Yes | Stable machine-readable error code |
| `message` | Yes | Human-readable summary |
| `errors` | No | Field-specific messages |

The HTTP status code carries the category. Clients should branch on
`code`, not on the message text.

## Validation failures

FastAPI raises `RequestValidationError` when a request body, path, or
query parameter fails Pydantic validation. The handler groups messages by
field, strips the `body` location prefix, and returns `422`:

```json
{
  "code": "validation_error",
  "message": "The request payload is invalid.",
  "errors": {
    "name": ["String should have at least 1 character"],
    "email": ["String should match pattern '^[^@\\s]+@[^@\\s]+\\.[^@\\s]+$'"],
    "password": ["String should have at least 8 characters"]
  }
}
```

Field names use dot notation for nested locations. A failure without a
field location is reported under `"body"`.

## Domain errors

Domain errors extend `ApplicationError` and declare how they render:

```python
from typing import ClassVar

from cobalt.app.exceptions.application_error import ApplicationError


class InvalidModelError(ApplicationError):
    status_code: ClassVar[int] = 422
    code: ClassVar[str] = "invalid_model"

    def __init__(self, model: str) -> None:
        super().__init__(f"The model [{model}] is not available.")
```

Because the metadata lives on the class, adding an error does not require
touching the handler. To attach field messages, set `self.errors` in the
constructor:

```python
self.errors = {"email": [str(self)]}
```

`InvalidCredentialsError` does this so clients can highlight the email
field.

## HTTP exceptions

`starlette.exceptions.HTTPException` and `fastapi.HTTPException` render
with:

```json
{
  "code": "http_error",
  "message": "<detail>"
}
```

The status code comes from the exception. This covers router `404`s,
health-check `503`s, and the JSON middleware's `406`/`415` responses. The
`HTTPException.headers` mapping is preserved on the response.

Use the `abort` helpers to raise one from application code:

```python
from cobalt.app.support.helpers import abort, abort_if, abort_unless

abort(409, "The resource is locked.")
abort_if(not user.active, 403, "The account is inactive.")
abort_unless(user.verified, 403, "Verify the account first.")
```

## Unexpected failures

Any other exception renders:

```json
{
  "code": "server_error",
  "message": "Internal server error."
}
```

with status `500`. The traceback is logged server-side; it is never
returned to the client.

## Logging

The handler logs:

- `request_rejected` at warning level for statuses below `500`;
- `request_failed` at error level for statuses `500` and above, with
  `exc_info`.

Both include `method`, `path`, `status`, `code`, and the exception class
name.

## Registering the handlers

`default_exception_handlers()` returns:

```python
{
    RequestValidationError: default_error_handler.handle,
    HTTPException: default_error_handler.handle,
    ApplicationError: default_error_handler.handle,
    Exception: default_error_handler.handle,
}
```

`create_app()` registers this mapping with `with_exceptions(...)`.
Custom handlers can be merged with the same builder method; a later
handler for the same key replaces the earlier one.

## JSON enforcement

Before a route runs, `ForceJsonMiddleware` enforces JSON:

- If the `Accept` header does not allow `application/json` (or `*/*`,
  `application/*`, or a `+json` media type), the response is `406`.
- If a request declares a body and its `Content-Type` is not
  `application/json` or a `+json` type, the response is `415`.

`OPTIONS` requests and paths in `http.json.ignore_paths` are exempt. The
default ignore list contains `/docs`, `/redoc`, and `/openapi.json`.
Health probes should not send `Accept: text/html`; they are not exempt.

## Full error reference

See the [API error reference](../api/errors.md) for every built-in code,
status, and trigger.
