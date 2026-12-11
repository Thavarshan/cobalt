"""Tests for route registration."""

from typing import Any

from fastapi import APIRouter, Depends
from fastapi.routing import APIRoute

from cobalt.routes import Route


class DummyController:
    """Controller used to exercise route registration."""

    def index(self) -> dict[str, str]:
        """Return a placeholder payload."""
        return {"ok": "true"}


def registered_route(router: APIRouter, index: int = 0) -> APIRoute:
    """Return route ``index`` registered on ``router``."""
    route = router.routes[index]
    assert isinstance(route, APIRoute)
    return route


def test_registers_every_http_verb() -> None:
    """Register get, post, put, patch and delete routes."""
    router = APIRouter()
    routes = Route(router)

    routes.get("/a", (DummyController, "index"))
    routes.post("/b", (DummyController, "index"))
    routes.put("/c", (DummyController, "index"))
    routes.patch("/d", (DummyController, "index"))
    routes.delete("/e", (DummyController, "index"))

    assert [registered_route(router, index).methods for index in range(5)] == [
        {"GET"},
        {"POST"},
        {"PUT"},
        {"PATCH"},
        {"DELETE"},
    ]


def test_passes_through_route_options() -> None:
    """Forward extra FastAPI options to the route."""
    router = APIRouter()
    route = Route(router)

    route.get(
        "/a",
        (DummyController, "index"),
        status_code=201,
        tags=["example"],
    )

    registered = registered_route(router)
    assert registered.status_code == 201
    assert registered.tags == ["example"]


def test_passes_through_route_dependencies() -> None:
    """Forward supplied dependencies to the route."""
    router = APIRouter()
    route = Route(router)
    dependency: Any = Depends(lambda: None)

    route.get(
        "/a",
        (DummyController, "index"),
        dependencies=[dependency],
    )

    assert registered_route(router).dependencies == [dependency]


def test_middleware_attaches_route_dependencies() -> None:
    """Attach per-route middleware with the Laravel-style chain."""
    router = APIRouter()
    routes = Route(router)

    def first_guard() -> None:
        return None

    def second_guard() -> None:
        return None

    registration = routes.get("/a", (DummyController, "index"))
    result = registration.middleware(first_guard, second_guard)

    assert result is registration
    route = registered_route(router)
    assert [item.dependency for item in route.dependencies] == [
        first_guard,
        second_guard,
    ]
