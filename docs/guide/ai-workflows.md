# AI workflows

AI workflows combine a model catalog, LangChain chat models, a LangGraph
graph, a durable queue job, and persisted run records.

## Model catalog

`models.yaml` defines the default model and the identifiers workflows may
use:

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

`ModelCatalog` exposes:

```python
catalog.default          # "gpt-4o-mini" or None
catalog.all()            # list[ModelDefinition]
```

`ModelDefinition` is a frozen dataclass with `id`, `name`, and
`provider`. `name` defaults to the id and `provider` to `"unknown"` when
omitted.

The catalog drives `GET /v1/models` and the factory's allow-list. The
factory currently always constructs a `ChatOpenAI` client; the `provider`
field is descriptive and does not select an SDK.

## Provider configuration

```yaml
checkpoint: "${AI_CHECKPOINT:-memory}"
openai:
  api_key: "${OPENAI_API_KEY:-}"
  base_url: "${OPENAI_BASE_URL:-https://api.openai.com/v1}"
  temperature: "${AI_TEMPERATURE:-0}"
```

| Variable | Meaning |
| --- | --- |
| `OPENAI_API_KEY` | API key passed to `ChatOpenAI` |
| `OPENAI_BASE_URL` | OpenAI-compatible endpoint |
| `AI_TEMPERATURE` | Sampling temperature (float) |
| `AI_CHECKPOINT` | `memory` or `postgres` |

## Chat model factory

`LangChainChatModelFactory.create(model=None)`:

1. Uses `model` or the catalog default.
2. Rejects a missing or unknown identifier with `InvalidModelError`
   (`422`, code `invalid_model`).
3. Builds `LangChainChatModel` around `ChatOpenAI`.
4. Wraps it in `CachedChatModel` when a cache is available.

```python
from cobalt.app.contracts.chat_model import ChatModelFactory

model = factory.create("gpt-4o-mini")
response = await model.complete("Summarize Cobalt.")
```

`ChatModel` is a protocol with one method, `complete(prompt) -> str`.
`LangChainChatModel` adapts a LangChain `BaseChatModel` by awaiting
`ainvoke` and returning string content.

### Cached completions

The cached wrapper uses:

```text
chat:<model_id>:<sha256(prompt)>
```

Cache hits return the stored string without calling the provider. Reads and
writes fail open. The key does not include the user, temperature, base URL,
or provider, so identical prompts share a response globally.

## Graph

```python
class WorkflowState(TypedDict):
    prompt: str
    response: str
```

`build_workflow_graph(chat_model, checkpointer=None)` creates a
single-node LangGraph:

```text
START → respond → END
```

The `respond` node calls `chat_model.complete(state["prompt"])` and writes
`state["response"]`. The graph is compiled with the configured
checkpointer.

```python
from cobalt.app.ai.graph import build_workflow_graph

graph = build_workflow_graph(model)
result = await graph.ainvoke({"prompt": "Hello", "response": ""})
```

## Checkpointing

`AiServiceProvider` provides a `BaseCheckpointSaver`:

- `AI_CHECKPOINT=memory` (default) — `MemorySaver`, process-local.
- `AI_CHECKPOINT=postgres` — `AsyncPostgresSaver` opened from the
  configured database connection string, with `setup()` run when the
  provider is first resolved (not necessarily at process start).

`postgres_checkpoint_url` removes the SQLAlchemy driver suffix (`+psycopg`)
so the value is a valid libpq connection string.

The current workflow service compiles a fresh graph and uses a random
`thread_id` per invocation, so checkpoints are written but not resumed.
Memory checkpoints grow for the lifetime of the process; Postgres
checkpoints accumulate rows. Use Postgres checkpointing only after adding a
resume strategy.

## Queued execution

`POST /v1/workflows/runs` calls `RunWorkflowAction`:

```python
run_id = uuid4()
await self.runs.add(
    WorkflowRunRecord(
        id=run_id,
        user_id=user_id,
        status="queued",
        model=model,
        prompt=prompt,
    ),
)
await self.jobs.dispatch(
    RunWorkflowJob(prompt=prompt, model=model, run_id=run_id, user_id=user_id),
)
return run_id
```

`RunWorkflowJob` runs on the `ai` queue with two attempts, a 10/60 second
backoff, and a 120-second timeout.

`WorkflowService.run`:

1. Loads the run record or raises `WorkflowRunNotFoundError`.
2. Sets `status = "running"` and saves.
3. Builds the graph and invokes it with the prompt.
4. On success sets `response`, `status = "completed"`, and saves.
5. On an `Exception` sets `status = "failed"`, `error` to
   `"<ExceptionType>: <message>"`, saves, and re-raises so the queue can
   retry.

The API reads the same record:

```json
{
  "run_id": "…",
  "status": "completed",
  "prompt": "Summarize Cobalt in one sentence.",
  "model": null,
  "response": "Cobalt is an experimental high-throughput AI workflow engine.",
  "error": null
}
```

`model` is the value supplied at queue time. When the request omits it, the
record stays `null` even though the factory used the configured default.

## Validation timing

The request model validates only that `prompt` is 1–4000 characters and
that `model`, when present, is at most 255 characters. The catalog check
happens in the worker factory. An unknown model therefore receives
`202 Accepted`, then fails during execution and is recorded on the run
(`status = "failed"`, `error = "InvalidModelError: The model [...] is not
available."`), subject to queue retries. See
[Known limitations](../reference/limitations.md).

## Calls outside the queue

You can use the graph directly for scripts, tests, or another delivery
layer:

```python
from cobalt.app.ai.factory import LangChainChatModelFactory
from cobalt.app.ai.graph import build_workflow_graph

model = factory.create("gpt-4o-mini")
graph = build_workflow_graph(model)
result = await graph.ainvoke({"prompt": "Hello", "response": ""})
print(result["response"])
```

If you need persistence and retries, queue a `RunWorkflowJob` instead.
