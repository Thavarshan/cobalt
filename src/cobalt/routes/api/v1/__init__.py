"""Version 1 API route definitions.

Each entry maps an HTTP verb and path to a controller action, for example
``(UserController, "index")``.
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
routes.get("/me", (AuthController, "me"), auth=True)
routes.get("/models", (ModelController, "index"), auth=True)
routes.post(
    "/logout",
    (AuthController, "logout"),
    auth=True,
    status_code=status.HTTP_204_NO_CONTENT,
)

routes.get("/users", (UserController, "index"), auth=True)
routes.get("/users/{user_id}", (UserController, "show"), auth=True)
routes.put("/users/{user_id}", (UserController, "update"), auth=True)
routes.delete(
    "/users/{user_id}",
    (UserController, "destroy"),
    auth=True,
    status_code=status.HTTP_204_NO_CONTENT,
)
