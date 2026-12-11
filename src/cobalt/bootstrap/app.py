"""Application bootstrap.

Builds the ASGI application with a fluent interface:
``Application.configure().with_routing(...).with_middleware(...).create()``.
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import TYPE_CHECKING, Any

from dishka.integrations.fastapi import setup_dishka
from fastapi import APIRouter, FastAPI

from cobalt.app.exceptions.error_handler import default_exception_handlers
from cobalt.app.http.middleware import MiddlewareClass, default_middleware
from cobalt.bootstrap import create_container
from cobalt.config import Config, load_config
from cobalt.routes import api_router

if TYPE_CHECKING:
    from collections.abc import AsyncIterator, Awaitable, Callable, Sequence

    from dishka import AsyncContainer, Provider
    from fastapi import Request
    from starlette.responses import Response

    ExceptionHandler = Callable[[Request, Any], Awaitable[Response]]


class Application:
    """Application bootstrapper."""

    def __init__(self, config: Config) -> None:
        """Create a builder for ``config``."""
        self.config = config
        self._providers: list[Provider] = []
        self._middleware: list[MiddlewareClass] = []
        self._exception_handlers: dict[
            int | type[Exception],
            ExceptionHandler,
        ] = {}
        self._routers: list[APIRouter] = []
        self._health: list[str] = []

    @classmethod
    def configure(cls, config: Config | None = None) -> Application:
        """Create an application builder, loading config by default."""
        return cls(config if config is not None else load_config())

    def with_providers(self, *providers: Provider) -> Application:
        """Register additional Dishka providers."""
        self._providers.extend(providers)
        return self

    def with_routing(
        self,
        *,
        api: APIRouter | None = None,
        health: str | Sequence[str] | None = ("/health", "/up"),
    ) -> Application:
        """Register application routes."""
        if api is not None:
            self._routers.append(api)
        if health is None:
            self._health = []
        elif isinstance(health, str):
            self._health = [health]
        else:
            self._health = list(health)
        return self

    def with_middleware(
        self,
        *middleware: MiddlewareClass,
    ) -> Application:
        """Register HTTP middleware."""
        self._middleware.extend(middleware)
        return self

    def with_exceptions(
        self,
        handlers: dict[int | type[Exception], ExceptionHandler],
    ) -> Application:
        """Register exception handlers."""
        self._exception_handlers.update(handlers)
        return self

    def create(self) -> FastAPI:
        """Build the FastAPI application and its Dishka container."""
        container = create_container(*self._providers)
        app = FastAPI(
            title=str(self.config.get("app.name", "Cobalt")),
            debug=bool(self.config.get("app.debug", False)),
            lifespan=self._lifespan,
        )
        for router in self._routers:
            app.include_router(router)
        if self._health:
            for path in self._health:
                app.add_api_route(
                    path,
                    health_check,
                    methods=["GET"],
                    tags=["health"],
                )
        for middleware in self._middleware:
            app.add_middleware(middleware)
        for exception, handler in self._exception_handlers.items():
            app.add_exception_handler(exception, handler)

        app.state.container = container
        app.state.config = self.config
        setup_dishka(container, app)
        return app

    @staticmethod
    @asynccontextmanager
    async def _lifespan(app: FastAPI) -> AsyncIterator[None]:
        """Dispose the Dishka container when the app shuts down."""
        yield
        container: AsyncContainer = app.state.container
        await container.close()


async def health_check() -> dict[str, str]:
    """Report that the application is running."""
    return {"status": "ok"}


def create_app() -> FastAPI:
    """Create the ASGI application served by uvicorn."""
    return (
        Application.configure()
        .with_routing(api=api_router(), health=("/health", "/up"))
        .with_middleware(*default_middleware())
        .with_exceptions(default_exception_handlers())
        .create()
    )
