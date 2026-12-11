"""Mailer contract.

This module implements the mailer contract.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from cobalt.app.mail.message import MailMessage


@runtime_checkable
class Mailer(Protocol):
    """Deliver mail messages.

    Implementations of this protocol provide these operations.
    """

    async def send(self, message: MailMessage) -> None:
        """Deliver ``message``.

        Args:
            message: Message text.
        """
        ...
