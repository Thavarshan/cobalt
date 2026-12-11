"""Application bootstrap.

Builds the ASGI application with a fluent interface:
``Application.configure().with_routing(...).with_middleware(...).create()``.
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import TYPE_CHECKING, Any

from dishka.integrations.fastapi import setup_dishka
from fastapi import APIRouter, FastAPI, HTTPException, Request
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from cobalt.app.exceptions.error_handler import default_exception_handlers
from cobalt.app.http.middleware import MiddlewareClass, default_middleware
from cobalt.app.support.garbage import collect_garbage, configure_garbage
from cobalt.bootstrap import create_container
from cobalt.config import Config, load_config
from cobalt.routes import api_router

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator, Awaitable, Callable, Sequence

    from dishka import AsyncContainer, Provider
    from starlette.responses import Response

    ExceptionHandler = Callable[[Request, Any], Awaitable[Response]]


class Application:
    """Application bootstrapper.

    Attributes:
        config: Application configuration.
    """

    def __init__(self, config: Config) -> None:
        """Create a builder for ``config``.

        Args:
            config: Application configuration.
        """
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
        """Create an application builder, loading config by default.

        Args:
            config: Application configuration.

        Returns:
            An application builder, loading config by default.
        """
        return cls(config if config is not None else load_config())

    def with_providers(self, *providers: Provider) -> Application:
        """Register additional Dishka providers.

        Args:
            providers: Provider instances to register.

        Returns:
            Additional Dishka providers.
        """
        self._providers.extend(providers)
        return self

    def with_routing(
        self,
        *,
        api: APIRouter | None = None,
        health: str | Sequence[str] | None = ("/health", "/up"),
    ) -> Application:
        """Register application routes.

        Args:
            api: A p i router |  none supplied by the caller.
            health: Health.

        Returns:
            Application routes.
        """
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
        """Register HTTP middleware.

        Args:
            middleware: Middleware classes to register.

        Returns:
            HTTP middleware.
        """
        self._middleware.extend(middleware)
        return self

    def with_exceptions(
        self,
        handlers: dict[int | type[Exception], ExceptionHandler],
    ) -> Application:
        """Register exception handlers.

        Args:
            handlers: Handlers.

        Returns:
            Exception handlers.
        """
        self._exception_handlers.update(handlers)
        return self

    def create(self) -> FastAPI:
        """Build the FastAPI application and its Dishka container.

        Returns:
            The FastAPI application and its Dishka container.
        """
        container = create_container(*self._providers)
        app = FastAPI(
            title=self.config.get_str("app.name", "Cobalt"),
            debug=self.config.get_bool("app.debug"),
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
        configure_garbage(self.config)
        return app

    @staticmethod
    @asynccontextmanager
    async def _lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
        """Dispose the Dishka container when the app shuts down."""
        yield
        container: AsyncContainer = app.state.container
        await container.close()
        collect_garbage()


async def health_check(request: Request) -> dict[str, str]:
    """Report readiness by verifying database connectivity.

    Args:
        request: Incoming HTTP request.

    Returns:
        Readiness by verifying database connectivity.
    """
    try:
        engine: AsyncEngine = await request.app.state.container.get(
            AsyncEngine,
        )
        async with engine.connect() as connection:
            await connection.execute(text("SELECT 1"))
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail="Database unavailable.",
        ) from exc
    return {"status": "ok"}


def create_app() -> FastAPI:
    """Create the ASGI application served by uvicorn.

    Returns:
        The ASGI application served by uvicorn.
    """
    return (
        Application.configure()
        .with_routing(api=api_router(), health=("/health", "/up"))
        .with_middleware(*default_middleware())
        .with_exceptions(default_exception_handlers())
        .create()
    )
