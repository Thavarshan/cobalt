"""User controller.

This module implements the user controller.
"""

from dishka import FromDishka

from cobalt.app.actions.delete_user import DeleteUserAction
from cobalt.app.actions.update_user import UpdateUserAction
from cobalt.app.contracts.user_manager import (
    UserManager,
)
from cobalt.app.http.controllers.controller import Controller
from cobalt.app.http.requests.update_user import UpdateUserRequest
from cobalt.app.http.resources.user import UserResource
from cobalt.app.http.resources.users import UsersResource
from cobalt.app.models.user import User
from cobalt.app.policies import UserPolicy


class UserController(Controller):
    """Handle requests for the authenticated user's own record.

    The requests for the authenticated user's own record is handled.
    """

    def __init__(self) -> None:
        """Bind the user policy used for authorization.

        The user policy used for authorization is bound.
        """
        self.policy = UserPolicy()

    async def index(self, current: FromDishka[User]) -> UsersResource:
        """List the authenticated user.

        Args:
            current: Current value.

        Returns:
            The authenticated user.
        """
        return UsersResource(
            data=[UserResource.model_validate(current)],
        )

    async def show(
        self,
        user_id: int,
        current: FromDishka[User],
        users: FromDishka[UserManager],
    ) -> UserResource:
        """Show the authenticated user.

        Args:
            user_id: Identifier of the user.
            current: Current value.
            users: User repository.

        Returns:
            The authenticated user.
        """
        record = await users.get(user_id)
        self.authorize("view", current, record)
        return UserResource.model_validate(record)

    async def update(
        self,
        user_id: int,
        current: FromDishka[User],
        users: FromDishka[UserManager],
        request: UpdateUserRequest,
        action: FromDishka[UpdateUserAction],
    ) -> UserResource:
        """Update the authenticated user.

        Args:
            user_id: Identifier of the user.
            current: Current value.
            users: User repository.
            request: Incoming HTTP request.
            action: Action to perform.

        Returns:
            The authenticated user.
        """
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

    async def destroy(
        self,
        user_id: int,
        current: FromDishka[User],
        users: FromDishka[UserManager],
        action: FromDishka[DeleteUserAction],
    ) -> None:
        """Delete the authenticated user.

        Args:
            user_id: Identifier of the user.
            current: Current value.
            users: User repository.
            action: Action to perform.
        """
        record = await users.get(user_id)
        self.authorize("delete", current, record)
        await action.execute(user_id)
