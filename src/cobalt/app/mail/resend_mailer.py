"""Resend mail transport."""

from __future__ import annotations

from typing import TYPE_CHECKING

import httpx
import structlog

if TYPE_CHECKING:
    from cobalt.app.mail.message import MailMessage

logger = structlog.get_logger(__name__)


class ResendMailer:
    """Deliver plain-text mail through the Resend API."""

    def __init__(
        self,
        *,
        api_key: str,
        sender: str,
        base_url: str = "https://api.resend.com",
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        """Store the API credentials and sender identity."""
        self._api_key = api_key
        self._sender = sender
        self._base_url = base_url.rstrip("/")
        self._transport = transport

    async def send(self, message: MailMessage) -> None:
        """Send ``message`` as a plain-text email."""
        if not self._api_key:
            logger.warning("mail_not_configured", to=message.to)
            return

        payload: dict[str, object] = {
            "from": self._sender,
            "to": [message.to],
            "subject": message.subject,
            "text": message.body,
        }
        headers: dict[str, str] = {
            "Authorization": f"Bearer {self._api_key}",
        }

        try:
            response = await self._post(payload, headers)
            response.raise_for_status()
        except httpx.HTTPError as exc:
            logger.error(
                "mail_delivery_failed",
                to=message.to,
                error=str(exc),
            )
            return

        logger.info(
            "mail_sent",
            to=message.to,
            subject=message.subject,
            provider="resend",
        )

    async def _post(
        self,
        payload: dict[str, object],
        headers: dict[str, str],
    ) -> httpx.Response:
        """Send the request through a short-lived client."""
        async with httpx.AsyncClient(
            base_url=self._base_url,
            timeout=10.0,
            transport=self._transport,
        ) as client:
            return await client.post(
                "/emails",
                headers=headers,
                json=payload,
            )
