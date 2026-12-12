# Quick start

This walkthrough assumes Cobalt is installed, `.env` contains an
`APP_KEY`, migrations have run, and the server is listening on
`http://127.0.0.1:8000`. See [Installation](installation.md) if you need
to set that up first.

## 1. Register a user

```bash
curl -sS -X POST http://127.0.0.1:8000/v1/register \
  -H 'Content-Type: application/json' \
  -d '{
    "name": "Ada Lovelace",
    "email": "ada@example.com",
    "password": "password123"
  }'
```

Response (`201 Created`):

```json
{
  "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "Bearer",
  "expires_in": 3600,
  "user": {
    "id": 1,
    "name": "Ada Lovelace",
    "email": "ada@example.com",
    "created_at": "2026-01-01T00:00:00+00:00"
  }
}
```

Store the token for the following requests:

```bash
export COBALT_TOKEN="paste-the-token-here"
```

## 2. Inspect the authenticated user

```bash
curl -sS http://127.0.0.1:8000/v1/me \
  -H "Authorization: Bearer $COBALT_TOKEN"
```

## 3. List available models

```bash
curl -sS http://127.0.0.1:8000/v1/models \
  -H "Authorization: Bearer $COBALT_TOKEN"
```

```json
{
  "default": "gpt-4o-mini",
  "data": [
    { "id": "gpt-4o-mini", "name": "GPT-4o mini", "provider": "openai" },
    { "id": "gpt-4o", "name": "GPT-4o", "provider": "openai" }
  ]
}
```

The catalog comes from `src/cobalt/config/models.yaml`. The model
identifier accepted by the workflow endpoint must be in this catalog.
The identifier is checked when the worker executes the run, not while
the request is accepted.

## 4. Queue an AI workflow run

```bash
curl -sS -X POST http://127.0.0.1:8000/v1/workflows/runs \
  -H "Authorization: Bearer $COBALT_TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"prompt": "Summarize Cobalt in one sentence."}'
```

Response (`202 Accepted`):

```json
{
  "run_id": "6f0f7ac8-9c4b-4d6a-ae63-3a9c4c4f2e11",
  "status": null,
  "prompt": null,
  "model": null,
  "response": null,
  "error": null
}
```

`202` means the run was persisted and queued. It does not mean the model
has answered yet.

## 5. Process the queue

Start a worker in another terminal:

```bash
make queue-work
```

The run is placed on the `ai` queue. To process only AI work:

```bash
make queue-work ARGS="--queue ai"
```

Worker output is structured. Look for `job_processed` with the
`RunWorkflowJob` path.

## 6. Read the run

```bash
curl -sS http://127.0.0.1:8000/v1/workflows/runs/$RUN_ID \
  -H "Authorization: Bearer $COBALT_TOKEN"
```

A completed run looks like:

```json
{
  "run_id": "6f0f7ac8-9c4b-4d6a-ae63-3a9c4c4f2e11",
  "status": "completed",
  "prompt": "Summarize Cobalt in one sentence.",
  "model": null,
  "response": "Cobalt is an experimental high-throughput AI workflow engine.",
  "error": null
}
```

Statuses move through `queued`, `running`, `completed`, and `failed`.
Only the user who created a run can read it; another user receives
`403`, and an unknown run receives `404`.

## 7. Update the profile

```bash
curl -sS -X PUT http://127.0.0.1:8000/v1/users/1 \
  -H "Authorization: Bearer $COBALT_TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"name": "Ada L."}'
```

Changing the password revokes every token issued before the change,
including the token used for the request:

```bash
curl -sS -X PUT http://127.0.0.1:8000/v1/users/1 \
  -H "Authorization: Bearer $COBALT_TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"password": "a-new-password"}'
```

## 8. Log out

```bash
curl -sS -X POST http://127.0.0.1:8000/v1/logout \
  -H "Authorization: Bearer $COBALT_TOKEN" \
  -i
```

Response (`204 No Content`). Logging out increments the user's token
version, so the token is rejected on subsequent requests.

## Where next?

- [Authentication guide](../guide/authentication.md) — JWT claims,
  revocation, and guards.
- [Queue guide](../guide/queues.md) — retries, timeouts, and custom jobs.
- [AI workflow guide](../guide/ai-workflows.md) — model catalog and
  checkpointing.
- [API reference](../api/index.md) — every endpoint and error code.
