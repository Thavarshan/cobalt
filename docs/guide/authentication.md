# Authentication

Cobalt uses stateless JSON Web Tokens (JWT) issued by `JwtService` and
verified by the `Authenticator` service. Authentication is a per-route
middleware declared with `.middleware(authenticate)`.

## Configuration

The active guard is selected by `auth.default` in `auth.yaml` (default
`api`). Each guard carries its own settings:

```yaml
default: "${AUTH_GUARD:-api}"
guards:
  api:
    secret: "${JWT_SECRET:-}"
    algorithm: "${JWT_ALGORITHM:-HS256}"
    ttl: "${JWT_TTL:-3600}"
    issuer: "${JWT_ISSUER:-cobalt}"
```

| Setting | Meaning |
| --- | --- |
| `secret` | HMAC signing secret. Falls back to `app.key` / `APP_KEY`. |
| `algorithm` | JWT algorithm, `HS256` by default. |
| `ttl` | Token lifetime in seconds, `3600` by default. |
| `issuer` | `iss` claim; verification requires the same issuer. |

Generate the application key before issuing tokens:

```bash
make key-generate
```

If neither `JWT_SECRET` nor `APP_KEY` is configured, building the JWT
service raises:

```text
The application key is not configured. Run `make key-generate` first.
```

## Token format

`JwtService.encode(user_id, version)` returns `(token, ttl)` with the
following claims:

```json
{
  "sub": "1",
  "ver": 0,
  "iat": 1767225600,
  "exp": 1767229200,
  "iss": "cobalt"
}
```

| Claim | Meaning |
| --- | --- |
| `sub` | User identifier as a string |
| `ver` | User token version at issue time |
| `iat` | Issued-at timestamp |
| `exp` | Expiry timestamp |
| `iss` | Issuer |

Tokens are signed, not encrypted. Do not put secrets in them.

## The bearer header

Protected routes require:

```http
Authorization: Bearer <token>
```

The guard extracts the value, rejects non-bearer schemes and empty
tokens with `401`, and decodes the token with the configured algorithm and
issuer. Invalid or expired tokens raise `InvalidTokenError`, which renders
as a `401` with:

```http
WWW-Authenticate: Bearer
```

## Request flow

```text
authenticate dependency
  └─ token_from_request()        parse Authorization header
      └─ resolve_user()
          ├─ request.state.user  reuse a user already resolved this request
          └─ AuthService.user_from_token()
              ├─ JwtService.decode()       verify signature/issuer/expiry
              ├─ token version check       compare `ver` with the user
              └─ cache / repository        load the user
```

The request-scoped `User` provider calls the same `resolve_user` helper.
A controller can therefore depend on `FromDishka[User]` and receive the
same object the guard resolved, without a second database read.

## Token version revocation

Every user row has an integer `token_version`. A token is accepted only
when its `ver` claim equals the user's current version.

The version is incremented when:

- the user logs out;
- the password is changed through the user update endpoint;
- `UserManager.revoke_tokens(user_id)` is called.

This invalidates **every** outstanding token for that user, not just the
one used to make the request. The user must log in again to receive a new
token.

Deleting a user also invalidates their tokens: the token references a
user that no longer exists, and resolution raises `InvalidTokenError`.

## Register and login

Registration hashes the password with bcrypt and immediately issues a
token:

```bash
curl -X POST http://127.0.0.1:8000/v1/register \
  -H 'Content-Type: application/json' \
  -d '{"name":"Ada","email":"ada@example.com","password":"password123"}'
```

Login verifies the password and issues a token:

```bash
curl -X POST http://127.0.0.1:8000/v1/login \
  -H 'Content-Type: application/json' \
  -d '{"email":"ada@example.com","password":"password123"}'
```

Both endpoints are throttled. A successful response has the shape:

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

## Using the token

```bash
curl http://127.0.0.1:8000/v1/me \
  -H "Authorization: Bearer $COBALT_TOKEN"
```

## Logout

```bash
curl -X POST http://127.0.0.1:8000/v1/logout \
  -H "Authorization: Bearer $COBALT_TOKEN"
```

Logout increments `token_version`, evicts the cached user snapshot, and
dispatches `UserLoggedOut`. The response is `204 No Content`.

## User cache

Resolved users are cached for `cache.user_ttl` seconds (default 60) under
the key `user:<id>`. The cache stores the user's fields, including the
password hash, so that repeated requests avoid a database lookup.

User updates, deletes, token revocations, and logouts evict the snapshot.
Cache failures are logged and swallowed: reads fall back to the database,
writes are best-effort. If eviction fails while Redis is unavailable, a
revoked or deleted token can remain accepted until the cached snapshot
expires. See [Known limitations](../reference/limitations.md).

## Implementing a custom authenticator

`Authenticator` is a `runtime_checkable` protocol:

```python
@runtime_checkable
class Authenticator(Protocol):
    async def register(self, *, name, email, password) -> AuthResult: ...
    async def login(self, *, email, password) -> AuthResult: ...
    async def user_from_token(self, token: str) -> User: ...
    async def logout(self, user: User) -> None: ...
```

Bind a different implementation in `AuthServiceProvider`. The guard only
needs `user_from_token`; controllers that use the action layer require the
rest. `AuthResult` pairs a `User` with `token` and `expires_in`.
