# Mail and notifications

Cobalt separates user-facing communication into two channels:

- **Mail** — plain-text transactional email delivered by Resend (or
  logged in development).
- **Notifications** — in-application messages delivered through a
  `Notifier` contract, logged by default.

Both are triggered by domain events and both are replaceable through
providers.

## Mail messages

`MailMessage` is a frozen dataclass:

```python
@dataclass(frozen=True, kw_only=True)
class MailMessage:
    to: str
    subject: str
    body: str
```

The default messages provide `for_user` constructors:

| Message | Subject |
| --- | --- |
| `WelcomeMail` | `Welcome to Cobalt` |
| `AccountUpdatedMail` | `Your Cobalt account was updated` |
| `AccountDeletedMail` | `Your Cobalt account was deleted` |

```python
mail = WelcomeMail.for_user(name="Ada", email="ada@example.com")
```

Mail bodies are plain text. There is no HTML or template layer.

## Transports

The `Mailer` contract has one method:

```python
async def send(self, message: MailMessage) -> None: ...
```

`MailServiceProvider` selects the transport:

| `mail.default` | Transport |
| --- | --- |
| `log` | `LogMailer` — logs the message |
| anything else | `ResendMailer` |

### Resend

`ResendMailer` posts to `<base_url>/emails` with a 10-second HTTP timeout:

```json
{
  "from": "Cobalt <noreply@example.com>",
  "to": ["ada@example.com"],
  "subject": "Welcome to Cobalt",
  "text": "Hi Ada, welcome to Cobalt."
}
```

Configuration:

```yaml
default: resend
from: "Cobalt <noreply@example.com>"
resend:
  api_key: "${RESEND_API_KEY:-}"
  base_url: "${RESEND_BASE_URL:-https://api.resend.com}"
```

If the API key is empty, `send` raises
`RuntimeError("Resend API key is not configured.")`. In production, set
`RESEND_API_KEY`. On a fresh development install, either configure the
key or set `MAIL_MAILER=log` to use the logging transport.

### Logging transport

```env
MAIL_MAILER=log
```

`LogMailer` writes a `mail_sent` event with the recipient, subject, and
body. It never performs network I/O.

## Delivery flow

Account emails are queued, not sent inline:

```text
UserService.create()
  └─ dispatch(UserRegistered)
      └─ SendWelcomeEmail listener
          └─ JobDispatcher.dispatch(SendWelcomeEmailJob)
              └─ worker (queue "mail")
                  └─ Mailer.send(WelcomeMail)
```

The HTTP request returns before Resend is contacted. Failures are retried
by the queue according to the job's `tries` and `backoff`; after
exhaustion the job is recorded in `failed_jobs`.

## Sending mail directly

Depend on the `Mailer` contract and send a message:

```python
from cobalt.app.contracts.mailer import Mailer
from cobalt.app.mail.message import MailMessage


class SendReceiptAction:
    def __init__(self, mailer: Mailer) -> None:
        self.mailer = mailer

    async def execute(self, email: str) -> None:
        await self.mailer.send(
            MailMessage(
                to=email,
                subject="Your receipt",
                body="Thanks for your order.",
            ),
        )
```

For work that can be slow or retried, dispatch a job that sends the mail
instead of sending from the request path.

## Adding a message

1. Create a frozen dataclass in `app/mail/`.
2. Add a `for_user` (or domain-specific) constructor.
3. Add a job in `app/jobs/` if delivery should be asynchronous.
4. Add a listener in `app/listeners/` and register it in
   `EventServiceProvider`.
5. Export the message from `app/mail/__init__.py`.

## Notifications

`Notification` is also a frozen dataclass:

```python
@dataclass(frozen=True, kw_only=True)
class Notification:
    recipient: str
    message: str
```

`AccountChangedNotification.for_user(email=..., message=...)` builds the
default account notification. The `Notifier` contract is:

```python
async def notify(self, notification: Notification) -> None: ...
```

`NotificationServiceProvider` always binds `LogNotifier`, which writes a
`notification_sent` event. There is no configuration selector for a real
transport yet. Replace the provider binding to integrate push, in-app
inbox, or another channel.

The `NotifyAccountChange` listener sends:

| Event | Message |
| --- | --- |
| `UserRegistered` | `Welcome to Cobalt.` |
| `UserUpdated` | `Your account details were updated.` |
| `UserDeleted` | `Your account was deleted.` |

## Testing transports

The protocols are small and easy to fake:

```python
class RecordingMailer:
    def __init__(self) -> None:
        self.messages = []

    async def send(self, message) -> None:
        self.messages.append(message)
```

Bind the fake in a test provider or call the job directly with it. The
test suite's `tests/unit/fakes.py` contains similar doubles.
