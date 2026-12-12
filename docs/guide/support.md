# Support utilities

`cobalt.app.support` contains small, dependency-free helpers used by the
application and available to your own code. Some are used only by tests or
documentation today; they are a utility surface, not part of the HTTP
contract.

## Value helpers

```python
from cobalt.app.support.helpers import (
    blank,
    filled,
    head,
    last,
    once,
    tap,
    transform,
)
```

| Helper | Returns |
| --- | --- |
| `tap(value, callback=None)` | `value`, after calling `callback(value)` |
| `once(function)` | A memoized wrapper keyed by arguments |
| `blank(value)` | `True` for `None`, blank strings, and empty sized values |
| `filled(value)` | `not blank(value)` |
| `transform(value, callback, default=None)` | `callback(value)` or `default` when `None` |
| `head(values, default=None)` | First item or default |
| `last(values, default=None)` | Last item or default |

`once` uses `functools.cache`, so arguments must be hashable and the
result is retained for the process lifetime.

## Retries

```python
from cobalt.app.support.helpers import retry, retry_async

payload = retry(3, fetch_payload, delay=0.25)
payload = await retry_async(3, fetch_payload_async, delay=0.25)
```

Both call the callback up to `times` attempts, sleeping `delay` seconds
between failures; `times` must be at least 1 or `ValueError` is raised.
By default every `Exception` is retried unless the attempt budget is spent.
Pass `should_retry` to narrow the decision:

```python
result = retry(
    3,
    fetch,
    should_retry=lambda error: not isinstance(error, ValueError),
)
```

The synchronous helper uses `time.sleep`; use `retry_async` inside async
code.

## Aborting a request

```python
from cobalt.app.support.helpers import abort, abort_if, abort_unless

abort(409, "The resource is locked.")
abort_if(not user.active, 403, "The account is inactive.")
abort_unless(user.verified, 403, "Verify the account first.")
```

These raise `starlette.exceptions.HTTPException`, which the central error
handler renders as the standard envelope with `code: "http_error"`.
`headers` is forwarded to the response.

## Attempt

`attempt` turns expected failures into data:

```python
from cobalt.app.support.attempt import Err, Ok, attempt

match await attempt(fetch_user(user_id), catch=TimeoutError):
    case Ok(user):
        print(user.name)
    case Err(error):
        logger.warning("lookup timed out", exc_info=error)
```

| Type | Meaning |
| --- | --- |
| `Ok(value)` | Success, even when `value` is `None` |
| `Err(error)` | A caught exception |
| `Result[T, E]` | `Ok[T] \| Err[E]` |

Only the types in `catch` are converted. Other exceptions and task
cancellation propagate. Use a normal `try`/`except` when handling is
local and one-off.

## Concurrency

```python
from cobalt.app.support.concurrency import concurrent_map
from cobalt.app.support.parallel import parallel_map

results = await concurrent_map(fetch_document, document_ids, limit=10)
scores = await parallel_map(score_document, documents, max_workers=4)
```

| Helper | Execution | Preserves order |
| --- | --- | --- |
| `concurrent_map` | Async tasks with an optional semaphore | Yes |
| `parallel_map` | Process pool run in a worker thread | Yes |

`concurrent_map` uses `asyncio.gather`; an exception propagates out of the
gather and the other tasks are not cancelled automatically by `gather`.
`parallel_map` uses `ProcessPoolExecutor`, so the function and items must
be picklable. Both return `[]` for empty input.

## Garbage collection

```python
from cobalt.app.support.garbage import (
    collect_garbage,
    collect_garbage_async,
    configure_garbage,
    freeze_garbage,
    tune_garbage,
)
```

| Helper | Effect |
| --- | --- |
| `configure_garbage(config)` | Apply `gc.yaml` thresholds and optional freeze |
| `tune_garbage((700, 10, 10))` | Set generational thresholds |
| `freeze_garbage()` | Exclude currently tracked objects from future scans |
| `collect_garbage(generation=2)` | Run a collection, return collected count |
| `collect_garbage_async(generation=2)` | Run it in a thread |

The application builder applies `gc.yaml` when it creates the app, and
the lifespan collects on shutdown. The queue worker collects every
`queue.gc_every_jobs` jobs.

## Password hashing

```python
from cobalt.app.support.hashing import (
    BcryptHasher,
    hash_password,
    verify_password,
)

hashed = hash_password("secret")
assert verify_password("secret", hashed)

hasher = BcryptHasher()
assert hasher.verify("secret", hasher.hash("secret"))
```

`BcryptHasher` implements the `Hasher` contract and is the default
binding. bcrypt has a 72-byte input limit and produces a salted hash.

## Application keys

```python
from cobalt.app.support.key import generate_key, write_app_key

key = generate_key()  # "base64:<32 random bytes>"
write_app_key(env_path, key, example=example_path)
```

`write_app_key` replaces the first `APP_KEY=` line, appends one when
missing, and seeds a missing file from the example file when available.
It never prints or logs the key.

## Lookups

```python
from cobalt.app.support.lookup import require_found

record = require_found(
    await repository.find(identifier),
    lambda: WorkflowRunNotFoundError(str(identifier)),
)
```

`require_found` returns the value or raises the error produced by the
factory. It keeps "load or fail" logic out of controllers.

## Path matching

```python
from cobalt.app.support.path import matches_path

matches_path("/docs/assets", ["/docs"])  # True
matches_path("/documentation", ["/docs"])  # False
```

A path matches when it equals a prefix or starts with
`prefix.rstrip("/") + "/"`.

## Integrity error translation

```python
from cobalt.app.support.transactions import translating_integrity_errors

async with translating_integrity_errors(
    lambda: EmailAlreadyRegisteredError(email),
):
    await repository.save(user)
```

The context manager catches SQLAlchemy `IntegrityError` and raises the
domain error (`from` the original). Other exceptions pass through.
