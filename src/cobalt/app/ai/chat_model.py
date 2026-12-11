"""LangChain-backed chat model.

This module implements the langChain-backed chat model.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from cobalt.app.contracts.chat_model import ChatModel

if TYPE_CHECKING:
    from langchain_core.language_models.chat_models import BaseChatModel


class LangChainChatModel(ChatModel):
    """Adapt a LangChain chat model to the chat model contract.

    Attributes:
        _model: Model name.
    """

    def __init__(self, model: BaseChatModel) -> None:
        """Store the underlying LangChain chat model.

        Args:
            model: Model name.
        """
        self._model = model

    async def complete(self, prompt: str) -> str:
        """Return the model's response to ``prompt`` as text.

        Args:
            prompt: Prompt text sent to the model.

        Returns:
            The model's response to ``prompt`` as text.
        """
        message = await self._model.ainvoke(prompt)
        content = message.content
        return content if isinstance(content, str) else str(content)
