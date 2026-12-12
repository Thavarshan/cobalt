# Health and documentation

These endpoints are registered directly on the FastAPI application, not
under `/v1`.

## Readiness

```http
GET /health
GET /up
```

Both execute `SELECT 1` against the configured database. They require no
authentication.

### Response `200 OK`

```json
{ "status": "ok" }
```

### Response `503 Service Unavailable`

If the database is unreachable:

```json
{
  "code": "http_error",
  "message": "Database unavailable."
}
```

The health handler obtains the engine from the Dishka container and opens
a connection. A failure raises an `HTTPException(503)`, which the central
error handler renders.

### Client requirements

Health routes are **not** in `http.json.ignore_paths`. A request that
sends `Accept: text/html` is rejected by `ForceJsonMiddleware` with `406`
before the handler runs. Probe clients should send `Accept: */*` or
`Accept: application/json`; most HTTP clients do by default.

The built-in `make docker-check` target probes `/health` with `curl`,
which sends `Accept: */*`.

## OpenAPI

| Endpoint | Content |
| --- | --- |
| `GET /openapi.json` | OpenAPI 3 document |
| `GET /docs` | Swagger UI |
| `GET /redoc` | ReDoc |
| `GET /docs/oauth2-redirect` | Swagger OAuth helper |

The documentation paths are exempt from JSON enforcement, so a browser
can request HTML.

FastAPI generates the document from the registered routes and Pydantic
models. The title comes from `app.name` (`Cobalt` by default), and debug
mode comes from `app.debug`.

### Authentication in Swagger

Protected routes use a bearer token extracted from the `Authorization`
header by a route dependency. The generated document describes the
endpoints and request bodies, but the bearer scheme is not declared as an
OpenAPI security scheme. Use the **Authorize** flow only if you add a
scheme definition, or call protected endpoints with `curl` and a header.

## Route not found

Unknown paths return the JSON error envelope with status `404`:

```json
{
  "code": "http_error",
  "message": "Not Found"
}
```

Unknown routes are not authentication errors; the router resolves them
after middleware and route dependencies.
