"""Notification service provider."""

from dishka import Provider, Scope, provide

from cobalt.app.contracts.notifier import Notifier
from cobalt.app.notifications import LogNotifier


class NotificationServiceProvider(Provider):
    """Bind the notification transport."""

    @provide(scope=Scope.APP)
    def notifier(self) -> Notifier:
        """Provide the notification transport."""
        return LogNotifier()
