"""Logging service provider."""

from __future__ import annotations

import logging

import structlog
from dishka import Provider

from cobalt.config import Config, load_config


class LoggingServiceProvider(Provider):
    """Configure structured logging when the container starts."""

    def __init__(self) -> None:
        """Apply the logging configuration from the YAML repository."""
        super().__init__()
        self.configure(load_config())

    @staticmethod
    def configure(config: Config) -> None:
        """Configure the standard library and ``structlog``."""
        level_name = str(config.get("logging.level", "INFO")).upper()
        level = logging.getLevelNamesMapping().get(level_name, logging.INFO)
        json_output = bool(config.get("logging.json", False))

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
