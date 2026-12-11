"""Mail delivery.

This module implements the mail delivery.
"""

from cobalt.app.mail.account_deleted import AccountDeletedMail
from cobalt.app.mail.account_updated import AccountUpdatedMail
from cobalt.app.mail.log_mailer import LogMailer
from cobalt.app.mail.message import MailMessage
from cobalt.app.mail.resend_mailer import ResendMailer
from cobalt.app.mail.welcome import WelcomeMail

__all__ = [
    "AccountDeletedMail",
    "AccountUpdatedMail",
    "LogMailer",
    "MailMessage",
    "ResendMailer",
    "WelcomeMail",
]
