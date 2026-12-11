"""Event dispatcher contract."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from cobalt.app.events.event import Event


@runtime_checkable
class EventDispatcher(Protocol):
    """Dispatch domain events to their registered listeners."""

    async def dispatch(self, event: Event) -> None:
        """Send ``event`` to every interested listener."""
