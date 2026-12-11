"""Version 1 API route definitions.

Each entry maps an HTTP verb and path to a controller action, for example
``(UserController, "index")``. Per-route middleware is attached Laravel-style
with ``.middleware(...)``: ``authenticate`` protects a route and ``throttle``
rate-limits it.
"""

from dishka.integrations.fastapi import DishkaRoute
from fastapi import APIRouter, status

from cobalt.app.auth.guards import authenticate
from cobalt.app.http.controllers.auth import AuthController
from cobalt.app.http.controllers.model import ModelController
from cobalt.app.http.controllers.user import UserController
from cobalt.app.http.controllers.workflow import WorkflowController
from cobalt.app.http.middleware.throttle import throttle
from cobalt.routes import Route

router = APIRouter(route_class=DishkaRoute)
routes = Route(router)

routes.post(
    "/register",
    (AuthController, "register"),
    status_code=status.HTTP_201_CREATED,
).middleware(throttle)
routes.post("/login", (AuthController, "login")).middleware(throttle)
routes.get("/me", (AuthController, "me")).middleware(authenticate)
routes.get("/models", (ModelController, "index")).middleware(authenticate)
routes.post(
    "/workflows/runs",
    (WorkflowController, "store"),
    status_code=status.HTTP_202_ACCEPTED,
).middleware(throttle, authenticate)
routes.get("/workflows/runs/{run_id}", (WorkflowController, "show")).middleware(
    authenticate,
)
routes.post(
    "/logout",
    (AuthController, "logout"),
    status_code=status.HTTP_204_NO_CONTENT,
).middleware(authenticate)

routes.get("/users", (UserController, "index")).middleware(authenticate)
routes.get("/users/{user_id}", (UserController, "show")).middleware(
    authenticate,
)
routes.put("/users/{user_id}", (UserController, "update")).middleware(
    authenticate,
)
routes.delete(
    "/users/{user_id}",
    (UserController, "destroy"),
    status_code=status.HTTP_204_NO_CONTENT,
).middleware(authenticate)
