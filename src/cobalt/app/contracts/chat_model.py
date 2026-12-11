"""Chat model contracts.

This module implements the chat model contracts.
"""

from typing import Protocol, runtime_checkable


@runtime_checkable
class ChatModel(Protocol):
    """Complete a prompt with a chat model.

    Implementations of this protocol provide these operations.
    """

    async def complete(self, prompt: str) -> str:
        """Return the model's response to ``prompt``.

        Args:
            prompt: Prompt text sent to the model.

        Returns:
            The model's response to ``prompt``.
        """
        ...


@runtime_checkable
class ChatModelFactory(Protocol):
    """Create chat models by identifier.

    Implementations of this protocol provide these operations.
    """

    def create(self, model: str | None = None) -> ChatModel:
        """Return the chat model for ``model`` or the configured default.

        Args:
            model: Model name.

        Returns:
            The chat model for ``model`` or the configured default.
        """
        ...
