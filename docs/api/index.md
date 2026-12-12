# API reference

Cobalt exposes a JSON-only HTTP API under `/v1`, plus unversioned health
and documentation endpoints.

- **Base URL:** `http://127.0.0.1:8000`
- **API prefix:** `/v1`
- **Content type:** `application/json` (and `application/*+json`)
- **Authentication:** `Authorization: Bearer <token>`
- **OpenAPI:** `GET /openapi.json`, Swagger UI at `/docs`, ReDoc at
  `/redoc`

## Endpoint summary

| Method | Path | Auth | Throttle | Purpose |
| --- | --- | --- | --- | --- |
| `POST` | `/v1/register` | No | Yes | Create a user and issue a token |
| `POST` | `/v1/login` | No | Yes | Authenticate and issue a token |
| `GET` | `/v1/me` | Yes | No | Read the authenticated user |
| `POST` | `/v1/logout` | Yes | No | Revoke the user's tokens |
| `GET` | `/v1/models` | Yes | No | List the configured model catalog |
| `POST` | `/v1/workflows/runs` | Yes | Yes | Queue an AI workflow run |
| `GET` | `/v1/workflows/runs/{run_id}` | Yes | No | Read a run owned by the caller |
| `GET` | `/v1/users` | Yes | No | List the caller's own record |
| `GET` | `/v1/users/{user_id}` | Yes | No | Read the caller's own record |
| `PUT` | `/v1/users/{user_id}` | Yes | No | Update the caller's own record |
| `DELETE` | `/v1/users/{user_id}` | Yes | No | Delete the caller's own record |
| `GET` | `/health` | No | No | Database readiness |
| `GET` | `/up` | No | No | Database readiness |

## Authentication

Protected endpoints require a bearer token obtained from `/v1/register` or
`/v1/login`:

```http
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
```

Missing, malformed, expired, or revoked tokens return `401`:

```json
{
  "code": "unauthenticated",
  "message": "Unauthenticated."
}
```

with `WWW-Authenticate: Bearer`.

Tokens are invalidated for all sessions when the user logs out, changes the
password, or has tokens revoked. See
[Authentication](../guide/authentication.md).

## Request conventions

- Request bodies must be JSON.
- Unknown JSON fields are ignored by request models.
- Path identifiers are integers for users and UUIDs for workflow runs.
- Field names in responses are snake_case.
- Timestamps are ISO 8601 with a timezone offset.

`ForceJsonMiddleware` rejects requests that do not accept JSON with `406`
and bodies without a JSON content type with `415`. It exempts `OPTIONS`
and `/docs`, `/redoc`, and `/openapi.json`.

## Response conventions

Single resources are returned as a bare object. Collections use a `data`
array:

```json
{ "data": [ ... ] }
```

Workflow creation returns a run envelope with only `run_id` populated;
the other fields are `null` until the run is read.

## Status codes

| Status | Meaning |
| --- | --- |
| `200` | Successful read or update |
| `201` | User registered |
| `202` | Workflow run accepted for asynchronous execution |
| `204` | Successful delete or logout; no body |
| `401` | Missing/invalid authentication |
| `403` | Authenticated but not authorized |
| `404` | Resource or route not found |
| `406` | Client does not accept JSON |
| `415` | Request body is not JSON |
| `422` | Validation failure or domain rule violation |
| `429` | Throttle limit exceeded |
| `500` | Unexpected server or job error |
| `503` | Health check: database unavailable |

## Throttling

Registration, login, and workflow creation are throttled per client
address, method, and path:

```yaml
throttle:
  max_attempts: 5
  window_seconds: 60
```

Exceeding the limit returns `429`:

```json
{
  "code": "too_many_requests",
  "message": "Too many attempts. Please try again later."
}
```

There is no `Retry-After` header. The counter is stored in Postgres and is
shared by web processes. Each route has an independent window.

## Errors

All errors use the envelope described in
[Error reference](errors.md):

```json
{
  "code": "forbidden",
  "message": "This action is unauthorized."
}
```

## Versioning

The API version is part of the path (`/v1`). Add a new router under
`routes/api/` and mount it with a new prefix to introduce another version;
do not change the meaning of an existing `/v1` response without a
migration plan.
