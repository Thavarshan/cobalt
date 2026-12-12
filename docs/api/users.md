# User endpoints

All user endpoints require authentication and operate on the caller's own
record. The path identifier exists for REST shape, but the policy rejects
access to another user's record.

## User resource

```json
{
  "id": 1,
  "name": "Ada",
  "email": "ada@example.com",
  "created_at": "2026-01-01T00:00:00+00:00"
}
```

| Field | Type | Meaning |
| --- | --- | --- |
| `id` | integer | User identifier |
| `name` | string | Display name |
| `email` | string | Email address |
| `created_at` | string | ISO 8601 timestamp |

The password hash and `token_version` are never serialized.

## List the current user

```http
GET /v1/users
Authorization: Bearer <token>
```

The collection endpoint intentionally returns only the authenticated user.
It never lists other accounts.

### Response `200 OK`

```json
{
  "data": [
    {
      "id": 1,
      "name": "Ada",
      "email": "ada@example.com",
      "created_at": "2026-01-01T00:00:00+00:00"
    }
  ]
}
```

### Errors

| Status | Code |
| --- | --- |
| `401` | `unauthenticated` |

## Show a user

```http
GET /v1/users/{user_id}
Authorization: Bearer <token>
```

### Path parameters

| Parameter | Type | Meaning |
| --- | --- | --- |
| `user_id` | integer | User identifier |

### Response `200 OK`

A `UserResource`.

### Errors

| Status | Code | Cause |
| --- | --- | --- |
| `401` | `unauthenticated` | Missing or invalid token |
| `404` | `user_not_found` | No user with that id |
| `403` | `forbidden` | The record belongs to another user |

```json
{
  "code": "user_not_found",
  "message": "User 999 not found."
}
```

## Update a user

```http
PUT /v1/users/{user_id}
Authorization: Bearer <token>
Content-Type: application/json
```

### Request body

All fields are optional; omitted fields keep their current value.

| Field | Type | Rules |
| --- | --- | --- |
| `name` | string or null | 1–255 characters |
| `email` | string or null | 3–255 characters, email pattern |
| `password` | string or null | 8–255 characters |

An empty object `{}` is valid. It still persists the record and dispatches
`UserUpdated`, which queues an account-updated email, sends a
notification, broadcasts, and logs.

### Example

```bash
curl -X PUT http://127.0.0.1:8000/v1/users/1 \
  -H "Authorization: Bearer $COBALT_TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"name":"Ada Lovelace"}'
```

### Response `200 OK`

The updated `UserResource`.

### Errors

| Status | Code | Cause |
| --- | --- | --- |
| `401` | `unauthenticated` | Missing or invalid token |
| `404` | `user_not_found` | No user with that id |
| `403` | `forbidden` | The record belongs to another user |
| `422` | `validation_error` | Invalid field |
| `422` | `email_already_registered` | Email belongs to another account |

### Password changes

Changing the password:

- hashes the new value with bcrypt;
- increments `token_version`;
- evicts the cached user;
- invalidates every token issued before the change.

The response succeeds, but the token used for the update no longer works.
Log in with the new password to obtain a fresh token.

## Delete a user

```http
DELETE /v1/users/{user_id}
Authorization: Bearer <token>
```

### Response `204 No Content`

No body.

### Errors

| Status | Code | Cause |
| --- | --- | --- |
| `401` | `unauthenticated` | Missing or invalid token |
| `404` | `user_not_found` | No user with that id |
| `403` | `forbidden` | The record belongs to another user |

### Side effects

- Deletes the user row.
- Evicts the cached snapshot.
- Dispatches `UserDeleted`, which queues the account-deleted email, sends
  a notification, broadcasts, and logs.
- Outstanding tokens stop resolving and return `401`.
- Workflow runs owned by the user are **not** deleted; there is no foreign
  key or cascade.

## Authorization order

The controller loads the record first, then authorizes:

1. missing record → `404`;
2. record owned by another user → `403`;
3. otherwise, perform the operation.

This lets a caller distinguish a missing id from an id they do not own.
If that distinction is sensitive, change the controller to authorize
without revealing which case occurred.
