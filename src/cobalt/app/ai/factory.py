"""LangChain chat model factory.

This module implements the langChain chat model factory.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from langchain_openai import ChatOpenAI
from pydantic import SecretStr

from cobalt.app.ai.cached_chat_model import CachedChatModel
from cobalt.app.ai.chat_model import LangChainChatModel
from cobalt.app.contracts.cache import Cache  # noqa: TC001 - Dishka reads it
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
        _cache: Cache holding chat completions, when configured.
        _ai_ttl: Lifetime of cached completions in seconds.
    """

    def __init__(
        self,
        config: Config,
        catalog: ModelCatalog,
        cache: Cache | None = None,
        ai_ttl: int = 3600,
    ) -> None:
        """Store the configuration, model catalog and cache.

        Args:
            config: Application configuration.
            catalog: Model catalog.
            cache: Cache holding chat completions, when configured.
            ai_ttl: Lifetime of cached completions in seconds.
        """
        self._config = config
        self._catalog = catalog
        self._cache = cache
        self._ai_ttl = ai_ttl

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

        chat_model = LangChainChatModel(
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
        if self._cache is None:
            return chat_model
        return CachedChatModel(
            chat_model,
            self._cache,
            model_id,
            ttl=self._ai_ttl,
        )
