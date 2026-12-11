"""Version 1 API route definitions.

Each entry maps an HTTP verb and path to a controller action, for example
``(UserController, "index")``. Authentication is enforced by the
``AuthenticateMiddleware`` for every protected path, so routes only declare
their transport-level options.
"""

from dishka.integrations.fastapi import DishkaRoute
from fastapi import APIRouter, status

from cobalt.app.http.controllers.auth import AuthController
from cobalt.app.http.controllers.model import ModelController
from cobalt.app.http.controllers.user import UserController
from cobalt.routes import Route

router = APIRouter(route_class=DishkaRoute)
routes = Route(router)

routes.post(
    "/register",
    (AuthController, "register"),
    status_code=status.HTTP_201_CREATED,
)
routes.post("/login", (AuthController, "login"))
routes.get("/me", (AuthController, "me"))
routes.get("/models", (ModelController, "index"))
routes.post(
    "/logout",
    (AuthController, "logout"),
    status_code=status.HTTP_204_NO_CONTENT,
)

routes.get("/users", (UserController, "index"))
routes.get("/users/{user_id}", (UserController, "show"))
routes.put("/users/{user_id}", (UserController, "update"))
routes.delete(
    "/users/{user_id}",
    (UserController, "destroy"),
    status_code=status.HTTP_204_NO_CONTENT,
)
