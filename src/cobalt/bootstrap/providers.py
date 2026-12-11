"""Registered service providers.

The provider list loaded by the container factory.
"""

from dishka import Provider

from cobalt.app.providers import (
    AiServiceProvider,
    AppServiceProvider,
    AuthServiceProvider,
    BroadcastingServiceProvider,
    DatabaseServiceProvider,
    EventServiceProvider,
    LoggingServiceProvider,
    MailServiceProvider,
    NotificationServiceProvider,
    QueueServiceProvider,
)

PROVIDERS: list[type[Provider]] = [
    LoggingServiceProvider,
    AppServiceProvider,
    DatabaseServiceProvider,
    QueueServiceProvider,
    MailServiceProvider,
    NotificationServiceProvider,
    BroadcastingServiceProvider,
    AuthServiceProvider,
    AiServiceProvider,
    EventServiceProvider,
]
