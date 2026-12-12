# Error reference

Every error response uses the same envelope:

```json
{
  "code": "validation_error",
  "message": "The request payload is invalid.",
  "errors": {
    "email": ["Invalid email address."]
  }
}
```

| Field | Type | Meaning |
| --- | --- | --- |
| `code` | string | Stable identifier for programmatic handling |
| `message` | string | Human-readable summary |
| `errors` | object (optional) | Field name → list of messages |

The `errors` object is present only when the error carries field messages.
A server error never includes a traceback.

## Framework errors

| Status | Code | Trigger |
| --- | --- | --- |
| `406` | `http_error` | `Accept` does not allow JSON |
| `415` | `http_error` | Body without a JSON `Content-Type` |
| `404` | `http_error` | Unknown path or other framework HTTP error |
| `503` | `http_error` | Health check cannot reach the database |
| `422` | `validation_error` | Request body/path/query validation |
| `500` | `server_error` | Unhandled exception |

Framework `HTTPException`s share `code: "http_error"`; the status and
`message` distinguish them. `HTTPException.headers` (for example
`WWW-Authenticate`) are preserved.

## Domain errors

| Status | Code | Default message | Exception |
| --- | --- | --- | --- |
| `401` | `unauthenticated` | `Unauthenticated.` | `AuthenticationError`, `InvalidTokenError` |
| `403` | `forbidden` | `This action is unauthorized.` | `ForbiddenError` |
| `404` | `user_not_found` | `User not found.` | `UserNotFoundError` |
| `404` | `workflow_run_not_found` | `Workflow run <id> not found.` | `WorkflowRunNotFoundError` |
| `422` | `email_already_registered` | `The email <email> is already registered.` | `EmailAlreadyRegisteredError` |
| `422` | `invalid_credentials` | `These credentials do not match our records.` | `InvalidCredentialsError` |
| `422` | `invalid_model` | `The model [<id>] is not available.` | `InvalidModelError` |
| `429` | `too_many_requests` | `Too many attempts. Please try again later.` | `TooManyRequestsError` |
| `500` | `invalid_job` | `The job [<path>] could not be resolved.` | `InvalidJobError` |

### `unauthenticated`

Raised by the guard when the header is missing or malformed, and by token
verification when the token is invalid, expired, has the wrong issuer, or
references a user/version that no longer exists.

```http
HTTP/1.1 401 Unauthorized
WWW-Authenticate: Bearer

{
  "code": "unauthenticated",
  "message": "Unauthenticated."
}
```

### `forbidden`

The authenticated user may not perform the action, typically because the
record belongs to another user.

```json
{
  "code": "forbidden",
  "message": "This action is unauthorized."
}
```

### `user_not_found`

The user id does not exist. The message includes the id when one is
known.

```json
{
  "code": "user_not_found",
  "message": "User 999 not found."
}
```

### `workflow_run_not_found`

The run id does not exist.

```json
{
  "code": "workflow_run_not_found",
  "message": "Workflow run 6f0f7ac8-9c4b-4d6a-ae63-3a9c4c4f2e11 not found."
}
```

### `email_already_registered`

Registration or an email update collided with an existing account.

```json
{
  "code": "email_already_registered",
  "message": "The email ada@example.com is already registered."
}
```

### `invalid_credentials`

Login failed. The error also carries a field message:

```json
{
  "code": "invalid_credentials",
  "message": "These credentials do not match our records.",
  "errors": {
    "email": ["These credentials do not match our records."]
  }
}
```

### `invalid_model`

The model identifier is missing from the catalog. In the current flow this
surfaces in the workflow worker, not on the create request.

```json
{
  "code": "invalid_model",
  "message": "The model [unknown-model] is not available."
}
```

### `too_many_requests`

The per-route fixed-window limit was exceeded.

```json
{
  "code": "too_many_requests",
  "message": "Too many attempts. Please try again later."
}
```

### `invalid_job`

A stored job path cannot be imported, does not resolve to a `Job`
subclass, or a handler parameter has no type annotation. This is a server
error and is written to `failed_jobs` after the attempt budget is spent.

## Validation errors

`validation_error` groups messages by field. Nested locations use dot
notation; a location without a field is reported as `body`.

```json
{
  "code": "validation_error",
  "message": "The request payload is invalid.",
  "errors": {
    "name": ["String should have at least 1 character"],
    "email": ["String should match pattern '…'"],
    "password": ["String should have at least 8 characters"]
  }
}
```

Path parameters are validated too. A non-UUID `run_id` returns `422`
rather than `404`.

## Adding an error

Create a subclass of `ApplicationError` and set the class attributes:

```python
from typing import ClassVar

from cobalt.app.exceptions.application_error import ApplicationError


class ConflictError(ApplicationError):
    status_code: ClassVar[int] = 409
    code: ClassVar[str] = "conflict"

    def __init__(self) -> None:
        super().__init__("The resource is in conflict.")
```

The central handler reads `status_code`, `code`, `headers`, and optional
`self.errors` from the instance. No handler registration is required.

Use `abort(status, message, headers=...)` for ad-hoc HTTP errors; they
render as `http_error`.

## Logging levels

| Status | Log event | Level |
| --- | --- | --- |
| `< 500` | `request_rejected` | warning |
| `>= 500` | `request_failed` | error, with `exc_info` |

Logs include `method`, `path`, `status`, `code`, and the exception class
name. Client-facing messages and server logs are intentionally separate.

## Known inconsistencies

- Some errors use `http_error` for distinct situations (routing,
  negotiation, media type, health).
- `email_already_registered`, `invalid_model`, and some other domain
  errors do not populate `errors`, even when a field is implicated.
- A missing application key fails on first use as a generic server error,
  not at startup.

See [Known limitations](../reference/limitations.md).
