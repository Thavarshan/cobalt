"""Notification service provider.

This module implements the notification service provider.
"""

# Dishka overloads are partially unknown under strict mode.
# pyright: reportUnknownVariableType=false

from dishka import Provider, Scope, provide

from cobalt.app.contracts.notifier import Notifier
from cobalt.app.notifications import LogNotifier


class NotificationServiceProvider(Provider):
    """Bind the notification transport.

    The notification transport is bound.
    """

    @provide(scope=Scope.APP)
    def notifier(self) -> Notifier:
        """Provide the notification transport.

        Returns:
            The notification transport.
        """
        return LogNotifier()
