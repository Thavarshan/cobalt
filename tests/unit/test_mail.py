"""Tests for mail messages and the logging mailer."""

from structlog.testing import capture_logs

from cobalt.app.mail import (
    AccountDeletedMail,
    AccountUpdatedMail,
    LogMailer,
    MailMessage,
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
