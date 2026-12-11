"""User controller."""

from dishka import FromDishka

from cobalt.app.actions.create_user import CreateUserAction
from cobalt.app.actions.delete_user import DeleteUserAction
from cobalt.app.actions.update_user import UpdateUserAction
from cobalt.app.contracts.user_manager import (
    UserManager,
)
from cobalt.app.http.requests.store_user import StoreUserRequest
from cobalt.app.http.requests.update_user import UpdateUserRequest
from cobalt.app.http.resources.user import UserResource
from cobalt.app.http.resources.users import UsersResource


class UserController:
    """Handle requests for the user resource."""

    async def index(self, users: FromDishka[UserManager]) -> UsersResource:
        """List every user."""
        records = await users.list()
        return UsersResource(
            data=[UserResource.model_validate(record) for record in records],
        )

    async def show(
        self,
        user_id: int,
        users: FromDishka[UserManager],
    ) -> UserResource:
        """Show a single user."""
        return UserResource.model_validate(await users.get(user_id))

    async def store(
        self,
        request: StoreUserRequest,
        action: FromDishka[CreateUserAction],
    ) -> UserResource:
        """Create a user."""
        return UserResource.model_validate(await action.execute(request))

    async def update(
        self,
        user_id: int,
        request: UpdateUserRequest,
        action: FromDishka[UpdateUserAction],
    ) -> UserResource:
        """Update a user."""
        return UserResource.model_validate(
            await action.execute(user_id, request),
        )

    async def destroy(
        self,
        user_id: int,
        action: FromDishka[DeleteUserAction],
    ) -> None:
        """Delete a user."""
        await action.execute(user_id)
