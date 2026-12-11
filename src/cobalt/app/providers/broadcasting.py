"""Broadcasting service provider."""

from dishka import Provider, Scope, provide

from cobalt.app.broadcasting import LogBroadcaster
from cobalt.app.contracts.broadcaster import Broadcaster


class BroadcastingServiceProvider(Provider):
    """Bind the realtime broadcaster."""

    @provide(scope=Scope.APP)
    def broadcaster(self) -> Broadcaster:
        """Provide the realtime broadcaster."""
        return LogBroadcaster()
