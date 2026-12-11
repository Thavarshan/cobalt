"""Notification concern for models."""


class Notifiable:
    """Expose the address used to deliver notifications."""

    @property
    def notification_email(self) -> str:
        """Return the notification email address."""
        message = "Notifiable models must define notification_email."
        raise NotImplementedError(message)
