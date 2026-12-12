# Broadcasting

Broadcasting publishes domain events to realtime channels. Cobalt keeps
this behind the `Broadcaster` contract so the domain layer does not depend
on a specific transport.

## Contract

```python
class Broadcaster(Protocol):
    async def broadcast(self, channel: str, event: Event) -> None: ...
```

Implementations receive the channel name and the immutable domain event.
They decide how to encode and deliver it.

## Default implementation

`BroadcastingServiceProvider` binds `LogBroadcaster`:

```python
async def broadcast(self, channel: str, event: Event) -> None:
    logger.info(
        "event_broadcast",
        channel=channel,
        event_name=event.event_name,
    )
```

No WebSocket, SSE, Redis pub/sub, or third-party service is included.

## Listener

`BroadcastUserEvent` listens for account lifecycle events and publishes
them on the `users` channel:

```python
async def handle(self, event: Event) -> None:
    if not isinstance(event, (UserRegistered, UserUpdated, UserDeleted)):
        return
    await self.broadcaster.broadcast("users", event)
```

The listener is registered for `UserRegistered`, `UserUpdated`, and
`UserDeleted` in `EventServiceProvider`.

## Adding a real transport

1. Implement `Broadcaster` in `app/broadcasting/`.
2. Replace the binding in `BroadcastingServiceProvider`.

```python
@provide(scope=Scope.APP)
def broadcaster(self) -> Broadcaster:
    return WebSocketBroadcaster()
```

Broadcast listeners are awaited inline inside the event dispatch chain.
A network-backed broadcaster therefore adds latency to the originating
request and can fail it. For production transports, consider having the
listener enqueue a job instead, so delivery happens on a worker.

## Event payload

The event is a frozen dataclass, not a JSON document. A transport must
serialize it explicitly, for example:

```python
import dataclasses

payload = {
    "event": event.event_name,
    **dataclasses.asdict(event),
    # After asdict(): its raw datetime would otherwise replace the string.
    "occurred_at": event.occurred_at.isoformat(),
}
```

Be deliberate about fields: `UserRegistered` includes the user's name and
email, which may be personal data in a public channel.
