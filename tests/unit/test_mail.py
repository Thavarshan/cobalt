"""Tests for mail messages and transports."""

import json

import httpx
from structlog.testing import capture_logs

from cobalt.app.mail import (
    AccountDeletedMail,
    AccountUpdatedMail,
    LogMailer,
    MailMessage,
    ResendMailer,
    WelcomeMail,
)


def test_message_factories() -> None:
    """Build the default account lifecycle messages."""
    welcome = WelcomeMail.for_user(name="Ada", email="ada@example.com")
    updated = AccountUpdatedMail.for_user(
        name="Ada",
        email="ada@example.com",
    )
    deleted = AccountDeletedMail.for_user(
        name="Ada",
        email="ada@example.com",
    )

    assert welcome.to == "ada@example.com"
    assert "welcome" in welcome.body.lower()
    assert updated.subject == "Your Cobalt account was updated"
    assert deleted.subject == "Your Cobalt account was deleted"


async def test_log_mailer_writes_a_log_entry() -> None:
    """Log the message instead of sending it externally."""
    message = MailMessage(
        to="ada@example.com",
        subject="Hello",
        body="Hi Ada",
    )

    with capture_logs() as logs:
        await LogMailer().send(message)

    assert logs[0]["event"] == "mail_sent"
    assert logs[0]["to"] == "ada@example.com"


async def test_resend_mailer_sends_a_text_email() -> None:
    """Send the message through the Resend API as plain text."""
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, json={"id": "email_1"})

    mailer = ResendMailer(
        api_key="resend-key",
        sender="Cobalt <noreply@example.com>",
        transport=httpx.MockTransport(handler),
    )

    with capture_logs() as logs:
        await mailer.send(
            MailMessage(
                to="ada@example.com",
                subject="Hello",
                body="Hi Ada",
            ),
        )

    request = requests[0]
    assert str(request.url) == "https://api.resend.com/emails"
    assert request.headers["Authorization"] == "Bearer resend-key"
    assert json.loads(request.content) == {
        "from": "Cobalt <noreply@example.com>",
        "to": ["ada@example.com"],
        "subject": "Hello",
        "text": "Hi Ada",
    }
    assert logs[0]["event"] == "mail_sent"
    assert logs[0]["provider"] == "resend"


async def test_resend_mailer_skips_sending_without_a_key() -> None:
    """Log a warning when the Resend API key is missing."""
    mailer = ResendMailer(
        api_key="",
        sender="Cobalt <noreply@example.com>",
    )

    with capture_logs() as logs:
        await mailer.send(
            MailMessage(
                to="ada@example.com",
                subject="Hello",
                body="Hi Ada",
            ),
        )

    assert logs[0]["event"] == "mail_not_configured"


async def test_resend_mailer_logs_delivery_failures() -> None:
    """Log Resend API failures without interrupting the caller."""
    mailer = ResendMailer(
        api_key="resend-key",
        sender="Cobalt <noreply@example.com>",
        transport=httpx.MockTransport(
            lambda request: httpx.Response(422, json={"message": "invalid"}),
        ),
    )

    with capture_logs() as logs:
        await mailer.send(
            MailMessage(
                to="ada@example.com",
                subject="Hello",
                body="Hi Ada",
            ),
        )

    assert logs[0]["event"] == "mail_delivery_failed"
    assert logs[0]["to"] == "ada@example.com"
    assert "error" in logs[0]
