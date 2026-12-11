"""Logging service provider.

This module implements the logging service provider.
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

import structlog
from dishka import Provider

if TYPE_CHECKING:
    from cobalt.config import Config


class LoggingServiceProvider(Provider):
    """Apply structured logging configuration at container creation.

    The structured logging configuration at container creation is applied.
    """

    @staticmethod
    def configure(config: Config) -> None:
        """Configure the standard library and ``structlog``.

        Args:
            config: Application configuration.
        """
        level_name = config.get_str("logging.level", "INFO").upper()
        level = logging.getLevelNamesMapping().get(level_name, logging.INFO)
        json_output = config.get_bool("logging.json")

        logging.basicConfig(
            format="%(message)s",
            level=level,
            force=True,
        )

        processors: list[structlog.types.Processor] = [
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso", utc=True),
        ]
        if json_output:
            processors.append(structlog.processors.format_exc_info)
            processors.append(structlog.processors.JSONRenderer())
        else:
            processors.append(structlog.dev.ConsoleRenderer())

        structlog.configure(
            processors=processors,
            wrapper_class=structlog.make_filtering_bound_logger(level),
            logger_factory=structlog.stdlib.LoggerFactory(),
            cache_logger_on_first_use=False,
        )
