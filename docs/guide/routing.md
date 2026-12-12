# Routing and controllers

Routes map an HTTP verb and path to a controller method. The route facade
is a thin Laravel-style layer over FastAPI's `APIRouter`, with one
addition: per-route middleware can be attached fluently.

## Declaring routes

All version 1 routes live in
`src/cobalt/routes/api/v1/__init__.py`:

```python
from dishka.integrations.fastapi import DishkaRoute
from fastapi import APIRouter, status

from cobalt.app.auth.guards import authenticate
from cobalt.app.http.controllers.auth import AuthController
from cobalt.app.http.controllers.user import UserController
from cobalt.app.http.middleware.throttle import throttle
from cobalt.routes import Route

router = APIRouter(route_class=DishkaRoute)
routes = Route(router)

routes.post(
    "/register",
    (AuthController, "register"),
    status_code=status.HTTP_201_CREATED,
).middleware(throttle)

routes.get("/me", (AuthController, "me")).middleware(authenticate)
```

`DishkaRoute` integrates request-scoped dependency injection into
FastAPI route handlers. The `Route` facade exposes:

| Method | HTTP verb |
| --- | --- |
| `routes.get(path, action, **options)` | `GET` |
| `routes.post(path, action, **options)` | `POST` |
| `routes.put(path, action, **options)` | `PUT` |
| `routes.patch(path, action, **options)` | `PATCH` |
| `routes.delete(path, action, **options)` | `DELETE` |

The action is a `(ControllerClass, "method_name")` tuple. The controller
is instantiated when the route module is imported and the bound method is
registered as the endpoint. Keep controllers stateless apart from
configuration such as a policy instance.

Extra keyword arguments are forwarded to `APIRouter.add_api_route`, so
`status_code`, `response_model`, `summary`, and similar options work as
usual.

The versioned router is mounted by `cobalt.routes.api_router()`:

```python
router = APIRouter()
router.include_router(v1_router, prefix="/v1")
```

Adding a route:

```python
routes.get(
    "/workflows/runs",
    (WorkflowController, "index"),
).middleware(authenticate)
```

## Per-route middleware

`RouteRegistration.middleware(*middleware)` registers each callable as a
FastAPI dependency on the route. The route is re-registered with the
accumulated dependencies, which is why chaining works:

```python
routes.post(
    "/workflows/runs",
    (WorkflowController, "store"),
    status_code=status.HTTP_202_ACCEPTED,
).middleware(throttle, authenticate)
```

The dependencies run in the order given. On that route, throttling counts
the request before authentication runs. On routes with `authenticate`,
the guard decodes the bearer token and stores the resolved user on
`request.state.user`. The request-scoped `User` provider reuses that
cached user, so the token is decoded once per request even when several
dependencies or controllers ask for the user.

Per-route middleware differs from global middleware: global middleware
wraps the ASGI application, while route middleware participates in
FastAPI dependency injection and can stop the request by raising a domain
error.

## Controllers

Controllers extend the base controller, which supplies the
`AuthorizesRequests` concern:

```python
from dishka import FromDishka

from cobalt.app.actions.update_user import UpdateUserAction
from cobalt.app.contracts.user_manager import UserManager
from cobalt.app.http.controllers.controller import Controller
from cobalt.app.http.requests.update_user import UpdateUserRequest
from cobalt.app.http.resources.user import UserResource
from cobalt.app.models.user import User
from cobalt.app.policies import UserPolicy


class UserController(Controller):
    def __init__(self) -> None:
        self.policy = UserPolicy()

    async def update(
        self,
        user_id: int,
        current: FromDishka[User],
        users: FromDishka[UserManager],
        request: UpdateUserRequest,
        action: FromDishka[UpdateUserAction],
    ) -> UserResource:
        record = await users.get(user_id)
        self.authorize("update", current, record)
        return UserResource.model_validate(
            await action.execute(
                user_id,
                name=request.name,
                email=request.email,
                password=request.password,
            ),
        )
```

Controllers are async, receive dependencies through `FromDishka[...]`
annotations, and return Pydantic models. FastAPI serializes the return
value.

## Request payloads

Request models in `app/http/requests/` are Pydantic `BaseModel` classes.
FastAPI validates the body before the controller runs and raises
`RequestValidationError` for failures. The central error handler turns
that into a `422` envelope with per-field messages.

```python
class UpdateUserRequest(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    email: str | None = Field(
        default=None,
        min_length=3,
        max_length=255,
        pattern=EMAIL_PATTERN,
    )
    password: str | None = Field(default=None, min_length=8, max_length=255)
```

Request models do not forbid unknown fields. Extra JSON properties are
ignored.

## Resources

Resources in `app/http/resources/` define the public response shape. This
keeps ORM models and internal fields out of the API.

```python
class UserResource(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str
    created_at: datetime
```

`model_validate(record)` builds a resource from an ORM object. Collection
resources wrap a list:

```python
class UsersResource(BaseModel):
    data: list[UserResource]
```

## Action → service → repository

The delivery layer calls a single-purpose action where one exists. Actions
receive contracts through constructor injection and do not import HTTP
types. Services own business rules and emit domain events. Repositories
own SQLAlchemy access.

```python
class RegisterUserAction:
    def __init__(self, auth: Authenticator) -> None:
        self.auth = auth

    async def execute(self, *, name, email, password) -> AuthResult:
        return await self.auth.register(
            name=name,
            email=email,
            password=password,
        )
```

Some read endpoints call the service or repository directly when no
additional orchestration is needed (`me`, `models`, `users.index`,
`workflows.show`). Mutations use actions.

## Route inventory

| Method | Path | Controller action | Middleware |
| --- | --- | --- | --- |
| `POST` | `/v1/register` | `AuthController.register` | throttle |
| `POST` | `/v1/login` | `AuthController.login` | throttle |
| `GET` | `/v1/me` | `AuthController.me` | authenticate |
| `POST` | `/v1/logout` | `AuthController.logout` | authenticate |
| `GET` | `/v1/models` | `ModelController.index` | authenticate |
| `POST` | `/v1/workflows/runs` | `WorkflowController.store` | throttle, authenticate |
| `GET` | `/v1/workflows/runs/{run_id}` | `WorkflowController.show` | authenticate |
| `GET` | `/v1/users` | `UserController.index` | authenticate |
| `GET` | `/v1/users/{user_id}` | `UserController.show` | authenticate |
| `PUT` | `/v1/users/{user_id}` | `UserController.update` | authenticate |
| `DELETE` | `/v1/users/{user_id}` | `UserController.destroy` | authenticate |

`GET /health` and `GET /up` are registered directly on the application.
