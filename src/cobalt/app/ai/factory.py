"""LangChain chat model factory.

This module implements the langChain chat model factory.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from langchain_openai import ChatOpenAI
from pydantic import SecretStr

from cobalt.app.ai.chat_model import LangChainChatModel
from cobalt.app.contracts.chat_model import ChatModelFactory
from cobalt.app.exceptions.invalid_model_error import InvalidModelError

if TYPE_CHECKING:
    from cobalt.app.contracts.chat_model import ChatModel
    from cobalt.app.services.model_catalog import ModelCatalog
    from cobalt.config import Config


class LangChainChatModelFactory(ChatModelFactory):
    """Create LangChain chat models for configured model identifiers.

    Attributes:
        _config: Application configuration.
        _catalog: Model catalog.
    """

    def __init__(self, config: Config, catalog: ModelCatalog) -> None:
        """Store the configuration and model catalog.

        Args:
            config: Application configuration.
            catalog: Model catalog.
        """
        self._config = config
        self._catalog = catalog

    def create(self, model: str | None = None) -> ChatModel:
        """Return the chat model for ``model`` or the configured default.

        Args:
            model: Model name.

        Returns:
            The chat model for ``model`` or the configured default.
        """
        model_id = model if model is not None else self._catalog.default
        available = {entry.id for entry in self._catalog.all()}
        if model_id is None or model_id not in available:
            raise InvalidModelError(model_id or "")

        return LangChainChatModel(
            ChatOpenAI(
                model=model_id,
                api_key=SecretStr(self._config.get_str("ai.openai.api_key")),
                base_url=self._config.get_str(
                    "ai.openai.base_url",
                    "https://api.openai.com/v1",
                ),
                temperature=self._config.get_float(
                    "ai.openai.temperature",
                ),
            ),
        )
