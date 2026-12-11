"""Event, mail, notification and broadcast service provider."""

from dishka import Provider, Scope, provide

from cobalt.app.broadcasting import LogBroadcaster
from cobalt.app.contracts.broadcaster import Broadcaster
from cobalt.app.contracts.event_dispatcher import EventDispatcher
from cobalt.app.contracts.mailer import Mailer
from cobalt.app.contracts.notifier import Notifier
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
from cobalt.app.mail import LogMailer
from cobalt.app.notifications import LogNotifier


class EventServiceProvider(Provider):
    """Wire domain events to mail, notifications and broadcasting."""

    @provide(scope=Scope.APP)
    def mailer(self) -> Mailer:
        """Provide the mail transport."""
        return LogMailer()

    @provide(scope=Scope.APP)
    def notifier(self) -> Notifier:
        """Provide the notification transport."""
        return LogNotifier()

    @provide(scope=Scope.APP)
    def broadcaster(self) -> Broadcaster:
        """Provide the realtime broadcaster."""
        return LogBroadcaster()

    send_welcome_email = provide(SendWelcomeEmail, scope=Scope.APP)
    send_account_updated_email = provide(
        SendAccountUpdatedEmail,
        scope=Scope.APP,
    )
    send_account_deleted_email = provide(
        SendAccountDeletedEmail,
        scope=Scope.APP,
    )
    notify_account_change = provide(NotifyAccountChange, scope=Scope.APP)
    broadcast_user_event = provide(BroadcastUserEvent, scope=Scope.APP)
    log_user_event = provide(LogUserEvent, scope=Scope.APP)

    @provide(scope=Scope.APP)
    def dispatcher(
        self,
        welcome: SendWelcomeEmail,
        updated: SendAccountUpdatedEmail,
        deleted: SendAccountDeletedEmail,
        notify: NotifyAccountChange,
        broadcast: BroadcastUserEvent,
        log: LogUserEvent,
    ) -> EventDispatcher:
        """Provide the dispatcher with the default listener map."""
        return SyncEventDispatcher(
            {
                UserRegistered: [welcome, notify, broadcast, log],
                UserUpdated: [updated, notify, broadcast, log],
                UserDeleted: [deleted, notify, broadcast, log],
                UserAuthenticated: [log],
                UserLoggedOut: [log],
            },
        )
