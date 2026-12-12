# Authentication endpoints

## Register

```http
POST /v1/register
Content-Type: application/json
```

Create a user and issue an access token. Throttled.

### Request body

| Field | Type | Required | Rules |
| --- | --- | --- | --- |
| `name` | string | Yes | 1–255 characters |
| `email` | string | Yes | 3–255 characters, must match the email pattern |
| `password` | string | Yes | 8–255 characters |

The email rule is:

```text
^[^@\s]+@[^@\s]+\.[^@\s]+$
```

### Example

```bash
curl -X POST http://127.0.0.1:8000/v1/register \
  -H 'Content-Type: application/json' \
  -d '{"name":"Ada","email":"ada@example.com","password":"password123"}'
```

### Response `201 Created`

```json
{
  "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "Bearer",
  "expires_in": 3600,
  "user": {
    "id": 1,
    "name": "Ada",
    "email": "ada@example.com",
    "created_at": "2026-01-01T00:00:00+00:00"
  }
}
```

| Field | Type | Meaning |
| --- | --- | --- |
| `token` | string | Signed JWT |
| `token_type` | string | Always `Bearer` |
| `expires_in` | integer | Token lifetime in seconds |
| `user` | object | `UserResource` for the new account |

### Errors

| Status | Code | Cause |
| --- | --- | --- |
| `422` | `validation_error` | Missing or invalid field |
| `422` | `email_already_registered` | Email is already in use |
| `429` | `too_many_requests` | Throttle exceeded |
| `406`/`415` | `http_error` | Non-JSON negotiation/body |

A duplicate email response:

```json
{
  "code": "email_already_registered",
  "message": "The email ada@example.com is already registered."
}
```

### Side effects

- Hashes the password with bcrypt.
- Dispatches `UserRegistered`.
- Queues a welcome email, sends a notification, broadcasts on `users`, and
  logs the event, in that order.

## Login

```http
POST /v1/login
Content-Type: application/json
```

Authenticate an existing user and issue a token. Throttled.

### Request body

| Field | Type | Required | Rules |
| --- | --- | --- | --- |
| `email` | string | Yes | 3–255 characters, email pattern |
| `password` | string | Yes | 1–255 characters |

### Example

```bash
curl -X POST http://127.0.0.1:8000/v1/login \
  -H 'Content-Type: application/json' \
  -d '{"email":"ada@example.com","password":"password123"}'
```

### Response `200 OK`

Same shape as registration:

```json
{
  "token": "…",
  "token_type": "Bearer",
  "expires_in": 3600,
  "user": {
    "id": 1,
    "name": "Ada",
    "email": "ada@example.com",
    "created_at": "2026-01-01T00:00:00+00:00"
  }
}
```

### Errors

| Status | Code | Cause |
| --- | --- | --- |
| `422` | `validation_error` | Missing or invalid field |
| `422` | `invalid_credentials` | Email/password do not match |
| `429` | `too_many_requests` | Throttle exceeded |

```json
{
  "code": "invalid_credentials",
  "message": "These credentials do not match our records.",
  "errors": {
    "email": ["These credentials do not match our records."]
  }
}
```

### Side effects

Dispatches `UserAuthenticated` and logs it.

## Current user

```http
GET /v1/me
Authorization: Bearer <token>
```

Return the user referenced by the token.

### Example

```bash
curl http://127.0.0.1:8000/v1/me \
  -H "Authorization: Bearer $COBALT_TOKEN"
```

### Response `200 OK`

```json
{
  "id": 1,
  "name": "Ada",
  "email": "ada@example.com",
  "created_at": "2026-01-01T00:00:00+00:00"
}
```

### Errors

| Status | Code | Cause |
| --- | --- | --- |
| `401` | `unauthenticated` | Missing, invalid, expired, or revoked token |

## Logout

```http
POST /v1/logout
Authorization: Bearer <token>
```

Revoke every outstanding token for the authenticated user.

### Example

```bash
curl -X POST http://127.0.0.1:8000/v1/logout \
  -H "Authorization: Bearer $COBALT_TOKEN" -i
```

### Response `204 No Content`

No body.

### Errors

| Status | Code | Cause |
| --- | --- | --- |
| `401` | `unauthenticated` | Missing or invalid token |

### Side effects

- Increments `users.token_version`.
- Evicts the cached user snapshot.
- Dispatches `UserLoggedOut`.

The token used for the request is rejected on subsequent requests, as are
all other tokens issued before the logout.
