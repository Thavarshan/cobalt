"""Notification concern for models."""


class Notifiable:
    """Expose the address used to deliver notifications."""

    @property
    def notification_email(self) -> str:
        """Return the model's notification email address."""
        email = getattr(self, "email", None)
        if not isinstance(email, str):
            message = "Notifiable models must define an email address."
            raise NotImplementedError(message)
        return email
