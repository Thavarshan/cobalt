# Contracts

Contracts are `typing.Protocol` definitions in
`src/cobalt/app/contracts/`. They let the application layer depend on
capabilities rather than concrete infrastructure. Default bindings are
declared in `src/cobalt/app/providers/` and registered by
`bootstrap/providers.py`.

## Default bindings

| Contract | Default implementation | Scope | Provider |
| --- | --- | --- | --- |
| `UserRepository` | `SqlUserRepository` | request | `AppServiceProvider` |
| `WorkflowRunRepository` | `SqlWorkflowRunRepository` | request | `AiServiceProvider` |
| `UserManager` | `UserService` | request | `AppServiceProvider` |
| `Authenticator` | `AuthService` | request | `AuthServiceProvider` |
| `TokenService` | `JwtService` | app | `AuthServiceProvider` |
| `Hasher` | `BcryptHasher` | app | `AppServiceProvider` |
| `EventDispatcher` | `SyncEventDispatcher` | request | `EventServiceProvider` |
| `JobDispatcher` | `QueueDispatcher` | request | `QueueServiceProvider` |
| `Mailer` | `ResendMailer` (`LogMailer` when configured) | app | `MailServiceProvider` |
| `Notifier` | `LogNotifier` | app | `NotificationServiceProvider` |
| `Broadcaster` | `LogBroadcaster` | app | `BroadcastingServiceProvider` |
| `ChatModelFactory` | `LangChainChatModelFactory` | app | `AiServiceProvider` |
| `Cache` | `RedisCache` (`MemoryCache` when configured) | app | `CacheServiceProvider` |
| `RateLimiter` | `SqlRateLimitRepository` | request | `DatabaseServiceProvider` |
| `WorkflowRunner` | `WorkflowService` | request | `AiServiceProvider` |
| `ChatModel` | `LangChainChatModel` | structural | no binding |
| `EventListener` | listener classes | structural | no binding |

`ChatModel` and `EventListener` are structural protocols: implementations
are passed explicitly or registered as concrete types, not resolved by the
protocol type.

## Protocol reference

### `UserRepository`

Persistence operations for users.

```python
async def find(self, identifier: int) -> User | None
async def find_by_email(self, email: str) -> User | None
async def all(self) -> Sequence[User]
async def first(self) -> User | None
async def add(self, instance: User) -> User
async def save(self, instance: User) -> User
async def delete(self, instance: User) -> None
async def email_exists(self, email: str) -> bool
```

### `WorkflowRunRepository`

```python
async def find(self, identifier: UUID) -> WorkflowRunRecord | None
async def add(self, instance: WorkflowRunRecord) -> WorkflowRunRecord
async def save(self, instance: WorkflowRunRecord) -> WorkflowRunRecord
```

### `UserManager`

Application-level user operations.

```python
async def list(self) -> Sequence[User]
async def first(self) -> User
async def get(self, user_id: int) -> User
async def authenticate(self, *, email: str, password: str) -> User
async def create(self, *, name: str, email: str, password: str) -> User
async def update(self, user_id: int, *, name=None, email=None, password=None) -> User
async def delete(self, user_id: int) -> None
async def revoke_tokens(self, user_id: int) -> None
```

### `Authenticator`

```python
async def register(self, *, name: str, email: str, password: str) -> AuthResult
async def login(self, *, email: str, password: str) -> AuthResult
async def user_from_token(self, token: str) -> User
async def logout(self, user: User) -> None
```

### `TokenService`

```python
def encode(self, user_id: int, version: int = 0) -> tuple[str, int]
def decode(self, token: str) -> Mapping[str, Any]
```

### `Hasher`

```python
def hash(self, value: str) -> str
def verify(self, value: str, hashed: str) -> bool
```

### `EventDispatcher`

```python
async def dispatch(self, event: Event) -> None
```

### `EventListener`

```python
async def handle(self, event: Event) -> None
```

### `JobDispatcher`

```python
async def dispatch(self, job: Job, *, delay: float = 0.0) -> UUID
```

### `Mailer`

```python
async def send(self, message: MailMessage) -> None
```

### `Notifier`

```python
async def notify(self, notification: Notification) -> None
```

### `Broadcaster`

```python
async def broadcast(self, channel: str, event: Event) -> None
```

### `ChatModel`

```python
async def complete(self, prompt: str) -> str
```

### `ChatModelFactory`

```python
def create(self, model: str | None = None) -> ChatModel
```

### `Cache`

```python
async def get(self, key: str) -> str | None
async def set(self, key: str, value: str, ttl: int | None = None) -> None
async def delete(self, *keys: str) -> None
```

### `RateLimiter`

```python
async def hit(self, key: str, limit: int, window: float) -> bool
```

### `WorkflowRunner`

```python
async def run(self, *, prompt: str, model: str | None = None, run_id: UUID) -> str
```

## Replacing a binding

Add a provider after the defaults, or edit the existing provider. Dishka
uses the last binding for a type.

```python
from dishka import Provider, Scope, provide

from cobalt.app.contracts.mailer import Mailer


class MailProvider(Provider):
    @provide(scope=Scope.APP)
    def mailer(self) -> Mailer:
        return MyMailer()
```

Register it when building the application:

```python
app = (
    Application.configure()
    .with_routing(api=api_router())
    .with_providers(MailProvider())
    .create()
)
```

For a new default, add the provider class to `PROVIDERS` in
`bootstrap/providers.py`.

## Scope guidance

| Scope | Use for |
| --- | --- |
| `Scope.APP` | Stateless clients, pools, configuration, JWTs, transports |
| `Scope.REQUEST` | Sessions, repositories, services, current user, actions |

A request scope is created per HTTP request and per queue job. Avoid
capturing request-scoped objects in application-scoped ones; the object
will outlive its session.
