"""Broadcasting service provider.

This module implements the broadcasting service provider.
"""

# Dishka overloads are partially unknown under strict mode.
# pyright: reportUnknownVariableType=false

from dishka import Provider, Scope, provide

from cobalt.app.broadcasting import LogBroadcaster
from cobalt.app.contracts.broadcaster import Broadcaster


class BroadcastingServiceProvider(Provider):
    """Bind the realtime broadcaster.

    The realtime broadcaster is bound.
    """

    @provide(scope=Scope.APP)
    def broadcaster(self) -> Broadcaster:
        """Provide the realtime broadcaster.

        Returns:
            The realtime broadcaster.
        """
        return LogBroadcaster()
