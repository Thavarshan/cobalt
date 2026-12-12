# Events and listeners

Cobalt is partially event driven. Services mutate state, dispatch an
immutable domain event, and listeners react. Listeners keep the core
operation small and make side effects replaceable.

## Event base

Events are frozen dataclasses with keyword-only fields:

```python
from dataclasses import dataclass
from cobalt.app.events.event import Event


@dataclass(frozen=True, kw_only=True)
class UserRegistered(Event):
    user_id: int
    name: str
    email: str
```

Every event inherits:

| Member | Meaning |
| --- | --- |
| `occurred_at` | UTC timestamp, set at construction |
| `event_name` | The class name, used in logs and broadcasts |

Because events are frozen, a listener cannot mutate the event. Create a
new event or pass data explicitly.

## Built-in events

| Event | Fields | Dispatched by |
| --- | --- | --- |
| `UserRegistered` | `user_id`, `name`, `email` | `UserService.create` |
| `UserUpdated` | `user_id`, `name`, `email` | `UserService.update` |
| `UserDeleted` | `user_id`, `name`, `email` | `UserService.delete` |
| `UserAuthenticated` | `user_id`, `email` | `AuthService.login` |
| `UserLoggedOut` | `user_id`, `email` | `AuthService.logout` |

## Dispatcher

`SyncEventDispatcher` is bound to the `EventDispatcher` contract. It
stores an event-type → listener-tuple map and calls each listener in
registration order:

```python
async def dispatch(self, event: Event) -> None:
    for listener in self._listeners.get(type(event), ()):
        await listener.handle(event)
```

Dispatch is sequential and awaited. A listener failure propagates to the
caller; other listeners for the same event do not run after a failure.
Listener failures are not isolated or retried by the dispatcher.

## Listener map

`EventServiceProvider.dispatcher()` wires the defaults:

| Event | Listeners (in order) |
| --- | --- |
| `UserRegistered` | welcome email, notification, broadcast, log |
| `UserUpdated` | account-updated email, notification, broadcast, log |
| `UserDeleted` | account-deleted email, notification, broadcast, log |
| `UserAuthenticated` | log |
| `UserLoggedOut` | log |

The mail listeners enqueue jobs instead of sending inline. The request
returns before any external delivery happens. Notification and broadcast
listeners call the `Notifier` and `Broadcaster` contracts, which default
to logging transports.

## Listener shape

A listener implements the `EventListener` protocol:

```python
class SendWelcomeEmail(EventListener):
    def __init__(self, jobs: JobDispatcher) -> None:
        self.jobs = jobs

    async def handle(self, event: Event) -> None:
        if not isinstance(event, UserRegistered):
            return
        await self.jobs.dispatch(
            SendWelcomeEmailJob(name=event.name, email=event.email),
        )
```

A listener registered for several events uses `isinstance` guards to
select the events it cares about. Unknown events are ignored.

## Adding a listener

1. Create a class in `app/listeners/` with an async `handle(event)`.
2. Declare dependencies in `__init__` so Dishka can inject them.
3. Register it in `EventServiceProvider` with the appropriate scope.
4. Add it to the relevant list in `dispatcher()`.

Request-scoped listeners (mail jobs) are provided at `Scope.REQUEST`
because they depend on the request-scoped job dispatcher. Stateless
listeners (log, notify, broadcast) are application-scoped.

## Adding an event

1. Create a frozen dataclass in `app/events/`.
2. Export it from `app/events/__init__.py`.
3. Dispatch it from a service using `DispatchesEvents.dispatch()`.
4. Register listeners in `EventServiceProvider`.

```python
class UserService(DispatchesEvents, UserManager):
    async def create(self, *, name, email, password):
        user = await self._persist(User(...))
        await self.dispatch(
            UserRegistered(
                user_id=user.id,
                name=user.name,
                email=user.email,
            ),
        )
        return user
```

`DispatchesEvents` expects the service to have an `events` attribute; the
constructor stores the injected `EventDispatcher` there.

## Timing and transactions

Services persist the record, then dispatch. The request-scoped database
session commits when the request ends. Events therefore run after the
write is staged but **before** the outer transaction commits.

A listener that raises can turn a successful mutation into a `500`.
Because the session provider rolls back on exception, the mutation is
rolled back with it in the common request path. Code that calls a service
outside a request scope should account for the same ordering. See
[Database](database.md) and
[Known limitations](../reference/limitations.md#events-and-transactions).
