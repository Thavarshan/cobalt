# Workflow run endpoints

AI workflow runs are queued asynchronously. Creating a run returns `202`
with an identifier; a worker on the `ai` queue performs the model call and
updates the persisted record.

## Workflow run resource

```json
{
  "run_id": "6f0f7ac8-9c4b-4d6a-ae63-3a9c4c4f2e11",
  "status": "completed",
  "prompt": "Summarize Cobalt in one sentence.",
  "model": "gpt-4o-mini",
  "response": "Cobalt is an experimental high-throughput AI workflow engine.",
  "error": null
}
```

| Field | Type | Meaning |
| --- | --- | --- |
| `run_id` | string (UUID) | Run identifier |
| `status` | string or null | `queued`, `running`, `completed`, or `failed` |
| `prompt` | string or null | Prompt submitted with the run |
| `model` | string or null | Model identifier supplied at queue time |
| `response` | string or null | Model response after completion |
| `error` | string or null | Failure summary after a failed run |

## Create a run

```http
POST /v1/workflows/runs
Authorization: Bearer <token>
Content-Type: application/json
```

Requires authentication and is throttled.

### Request body

| Field | Type | Required | Rules |
| --- | --- | --- | --- |
| `prompt` | string | Yes | 1–4000 characters |
| `model` | string or null | No | Max 255 characters |

When `model` is omitted or `null`, the worker uses `models.default`.

### Example

```bash
curl -X POST http://127.0.0.1:8000/v1/workflows/runs \
  -H "Authorization: Bearer $COBALT_TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"prompt":"Summarize Cobalt in one sentence.","model":"gpt-4o-mini"}'
```

### Response `202 Accepted`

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

Only `run_id` is populated. Persisted fields are available from the show
endpoint.

### Errors

| Status | Code | Cause |
| --- | --- | --- |
| `401` | `unauthenticated` | Missing or invalid token |
| `422` | `validation_error` | Prompt missing, empty, or too long; model too long |
| `429` | `too_many_requests` | Throttle exceeded |

An unknown model is **not** rejected here. The run is accepted and fails
later in the worker with `InvalidModelError`:

```json
{
  "run_id": "…",
  "status": "failed",
  "prompt": "…",
  "model": "unknown-model",
  "response": null,
  "error": "InvalidModelError: The model [unknown-model] is not available."
}
```

### Side effects

- Inserts a `workflow_runs` row with `status = "queued"`.
- Dispatches `RunWorkflowJob` to the `ai` queue with a 120-second timeout,
  two attempts, and a 10/60 second backoff.
- The run and job writes use the request-scoped session. When a request
  transaction is already active (for example after the throttle check's
  read), both are committed together at the end of the request.

## Show a run

```http
GET /v1/workflows/runs/{run_id}
Authorization: Bearer <token>
```

Return a run owned by the authenticated user.

### Path parameters

| Parameter | Type | Meaning |
| --- | --- | --- |
| `run_id` | UUID | Run identifier |

### Example

```bash
curl http://127.0.0.1:8000/v1/workflows/runs/$RUN_ID \
  -H "Authorization: Bearer $COBALT_TOKEN"
```

### Response `200 OK`

A `WorkflowRunResource`, as shown above.

### Errors

| Status | Code | Cause |
| --- | --- | --- |
| `401` | `unauthenticated` | Missing or invalid token |
| `404` | `workflow_run_not_found` | No run with that id |
| `403` | `forbidden` | The run belongs to another user |
| `422` | `validation_error` | Path is not a valid UUID |

```json
{
  "code": "workflow_run_not_found",
  "message": "Workflow run 6f0f7ac8-9c4b-4d6a-ae63-3a9c4c4f2e11 not found."
}
```

## Status lifecycle

```text
queued ──> running ──> completed
                    └─> failed
```

| Status | Meaning |
| --- | --- |
| `queued` | Row exists and the job is waiting |
| `running` | A worker is executing the graph |
| `completed` | `response` contains the model output |
| `failed` | `error` contains the failure summary |

`status` is `null` only in the creation response, before the run is read
back.

The service sets `running` before invoking the graph. On a normal
exception it sets `failed`, stores `error`, and re-raises so the queue can
retry. A retry can move a run from `failed` back to `running`. A worker
timeout raises `asyncio.CancelledError`, which is not caught by the
service, so a timed-out run can remain `running`.

## Default model

If `model` is omitted, the record's `model` column remains `null`. The
worker still uses the configured default. The show response therefore
reports `model: null` for default-model runs.

## Working with the queue

```bash
# Process AI jobs only
make queue-work ARGS="--queue ai"

# Process one batch and exit
make queue-work ARGS="--once --queue ai"

# Inspect pending and failed counts
make queue-status
```

See [Queues and jobs](../guide/queues.md) for retry and timeout details.
