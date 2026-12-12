# Model endpoints

## List models

```http
GET /v1/models
Authorization: Bearer <token>
```

Return the configured model catalog and the default model identifier.
The catalog is read from `src/cobalt/config/models.yaml`.

### Response `200 OK`

```json
{
  "default": "gpt-4o-mini",
  "data": [
    {
      "id": "gpt-4o-mini",
      "name": "GPT-4o mini",
      "provider": "openai"
    },
    {
      "id": "gpt-4o",
      "name": "GPT-4o",
      "provider": "openai"
    }
  ]
}
```

| Field | Type | Meaning |
| --- | --- | --- |
| `default` | string or null | Identifier used when a workflow omits `model` |
| `data` | array | Catalog entries |
| `data[].id` | string | Identifier accepted by workflow requests |
| `data[].name` | string | Human-readable name |
| `data[].provider` | string | Descriptive provider label |

### Errors

| Status | Code | Cause |
| --- | --- | --- |
| `401` | `unauthenticated` | Missing, invalid, or expired token |

## Catalog configuration

```yaml
default: gpt-4o-mini
catalog:
  - id: gpt-4o-mini
    name: GPT-4o mini
    provider: openai
  - id: gpt-4o
    name: GPT-4o
    provider: openai
```

`name` defaults to the id and `provider` to `"unknown"` when omitted.

The catalog controls:

- what this endpoint returns;
- which identifiers the chat model factory accepts;
- whether a workflow run can construct a model when the worker executes.

The `provider` field is descriptive. The factory currently constructs a
`ChatOpenAI` client for every entry, regardless of the label. To add a
model, append an entry with a unique `id` and restart the application and
workers so the configuration cache is rebuilt.

## Model validation timing

`POST /v1/workflows/runs` does not check the catalog while accepting the
request. An unknown `model` is accepted with `202`; the failure occurs in
the worker when `LangChainChatModelFactory.create` raises
`InvalidModelError`. The run is then recorded as `failed` with an error
string. See [Workflow run endpoints](workflows.md).
