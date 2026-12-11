"""Tests for Laravel-style route registration."""

from typing import Any

from fastapi import APIRouter, Depends
from fastapi.routing import APIRoute

from cobalt.app.auth.guards import authenticate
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


def test_auth_appends_guard_dependency() -> None:
    """Attach the authentication guard when requested."""
    router = APIRouter()
    route = Route(router)
    existing = Depends(authenticate)

    route.get(
        "/a",
        (DummyController, "index"),
        auth=True,
        dependencies=[existing],
    )
    route.get("/b", (DummyController, "index"))

    protected = registered_route(router)
    dependencies: list[Any] = protected.dependencies
    assert len(dependencies) == 2
    assert dependencies[0] is existing
    assert dependencies[1].dependency is authenticate

    public = router.routes[1]
    assert isinstance(public, APIRoute)
    assert public.dependencies == []
