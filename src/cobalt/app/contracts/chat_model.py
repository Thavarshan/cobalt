"""Chat model contracts."""

from typing import Protocol, runtime_checkable


@runtime_checkable
class ChatModel(Protocol):
    """Complete a prompt with a chat model."""

    async def complete(self, prompt: str) -> str:
        """Return the model's response to ``prompt``."""


@runtime_checkable
class ChatModelFactory(Protocol):
    """Create chat models by identifier."""

    def create(self, model: str | None = None) -> ChatModel:
        """Return the chat model for ``model`` or the configured default."""
