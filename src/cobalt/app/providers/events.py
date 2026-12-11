"""Domain event service provider.

This module implements the domain event service provider.
"""

# Dishka overloads are partially unknown under strict mode.
# pyright: reportUnknownVariableType=false

from dishka import Provider, Scope, provide

from cobalt.app.contracts.event_dispatcher import EventDispatcher
from cobalt.app.events import (
    SyncEventDispatcher,
    UserAuthenticated,
    UserDeleted,
    UserLoggedOut,
    UserRegistered,
    UserUpdated,
)
from cobalt.app.listeners import (
    BroadcastUserEvent,
    LogUserEvent,
    NotifyAccountChange,
    SendAccountDeletedEmail,
    SendAccountUpdatedEmail,
    SendWelcomeEmail,
)


class EventServiceProvider(Provider):
    """Wire domain events to their listeners.

    This class wires domain events to their listeners.
    """

    send_welcome_email = provide(SendWelcomeEmail, scope=Scope.REQUEST)
    send_account_updated_email = provide(
        SendAccountUpdatedEmail,
        scope=Scope.REQUEST,
    )
    send_account_deleted_email = provide(
        SendAccountDeletedEmail,
        scope=Scope.REQUEST,
    )
    notify_account_change = provide(NotifyAccountChange, scope=Scope.APP)
    broadcast_user_event = provide(BroadcastUserEvent, scope=Scope.APP)
    log_user_event = provide(LogUserEvent, scope=Scope.APP)

    @provide(scope=Scope.REQUEST)
    def dispatcher(
        self,
        welcome: SendWelcomeEmail,
        updated: SendAccountUpdatedEmail,
        deleted: SendAccountDeletedEmail,
        notify: NotifyAccountChange,
        broadcast: BroadcastUserEvent,
        log: LogUserEvent,
    ) -> EventDispatcher:
        """Provide the dispatcher with the default listener map.

        Args:
            welcome: Send welcome email supplied by the caller.
            updated: Send account updated email supplied by the caller.
            deleted: Send account deleted email supplied by the caller.
            notify: Notify account change supplied by the caller.
            broadcast: Broadcast user event supplied by the caller.
            log: Log user event supplied by the caller.

        Returns:
            The dispatcher with the default listener map.
        """
        return SyncEventDispatcher(
            {
                UserRegistered: [welcome, notify, broadcast, log],
                UserUpdated: [updated, notify, broadcast, log],
                UserDeleted: [deleted, notify, broadcast, log],
                UserAuthenticated: [log],
                UserLoggedOut: [log],
            },
        )
