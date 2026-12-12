# Authorization

Authorization answers a different question from authentication:
authentication establishes **who** is making the request; authorization
decides **what** that user may do.

Cobalt uses Laravel-style policies and an `AuthorizesRequests` concern on
controllers.

## The concern

`Controller` extends `AuthorizesRequests`:

```python
class AuthorizesRequests:
    policy: Any

    def authorize(self, action: str, *args: Any) -> None:
        if not getattr(self.policy, action)(*args):
            raise ForbiddenError
```

A controller binds its policy in `__init__` and calls `authorize` before a
mutation or sensitive read:

```python
class UserController(Controller):
    def __init__(self) -> None:
        self.policy = UserPolicy()

    async def show(
        self,
        user_id: int,
        current: FromDishka[User],
        users: FromDishka[UserManager],
    ) -> UserResource:
        record = await users.get(user_id)
        self.authorize("view", current, record)
        return UserResource.model_validate(record)
```

The first argument is the authenticated user; the second is the record
being accessed. The policy method returns a boolean. A `False` result
raises `ForbiddenError`, which renders as `403` with code `forbidden`.

## UserPolicy

`UserPolicy` allows every action only on the user's own record:

| Method | Rule |
| --- | --- |
| `view(user, record)` | `user.id == record.id` |
| `update(user, record)` | `user.id == record.id` |
| `delete(user, record)` | `user.id == record.id` |

This is why `GET /v1/users` returns only the current user and why access
to another user's record returns `403`.

## WorkflowRunPolicy

`WorkflowRunPolicy` allows `view` only when the run belongs to the
authenticated user:

```python
def view(self, user: User, record: WorkflowRunRecord) -> bool:
    return user.id == record.user_id
```

`WorkflowController.show` first loads the run, raising `404` when it does
not exist, then authorizes it, returning `403` for another user's run.

## Adding a policy

1. Create `app/policies/<resource>.py`.

```python
from cobalt.app.models.post import Post


class PostPolicy:
    def view(self, user, record: Post) -> bool:
        return record.published or record.author_id == user.id

    def update(self, user, record: Post) -> bool:
        return record.author_id == user.id
```

2. Bind it in the controller that handles the resource.
3. Call `self.authorize("update", current, record)` before mutating.
4. Add focused tests for allowed and denied paths.

Policies are plain classes with no dependencies. If a policy needs a
service, inject it into the controller and pass the result to the policy,
or promote the policy to a container-managed object.

## Error behaviour

| Situation | Result |
| --- | --- |
| No token | `401 unauthenticated` |
| Invalid/expired token | `401 unauthenticated` |
| Record missing | `404 user_not_found` / `404 workflow_run_not_found` |
| Record belongs to another user | `403 forbidden` |

The current controllers load the record before authorizing it. A caller
can therefore distinguish "does not exist" (`404`) from "exists but is not
yours" (`403`). This is documented as a known limitation; if resource
existence must not leak, authorize before revealing the lookup result.

## Authorization is not authentication

`AuthController` and `ModelController` inherit the concern but do not bind
a policy, because they never call `authorize`. If you add an authorization
check to those controllers, bind a policy first; otherwise
`self.policy` is missing and the request fails with a server error.
