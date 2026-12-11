"""Authentication controller.

This module implements the authentication controller.
"""

from dishka import FromDishka

from cobalt.app.actions.login import LoginUserAction
from cobalt.app.actions.register_user import RegisterUserAction
from cobalt.app.contracts.authenticator import (
    Authenticator,
)
from cobalt.app.http.controllers.controller import Controller
from cobalt.app.http.requests.login_user import LoginUserRequest
from cobalt.app.http.requests.store_user import StoreUserRequest
from cobalt.app.http.resources.auth import AuthResource
from cobalt.app.http.resources.user import UserResource
from cobalt.app.models.user import User


class AuthController(Controller):
    """Handle registration and authentication requests.

    The registration and authentication requests is handled.
    """

    async def register(
        self,
        request: StoreUserRequest,
        action: FromDishka[RegisterUserAction],
    ) -> AuthResource:
        """Register a user and return an access token.

        Args:
            request: Incoming HTTP request.
            action: Action to perform.

        Returns:
            A user and return an access token.
        """
        return AuthResource.from_result(
            await action.execute(
                name=request.name,
                email=request.email,
                password=request.password,
            ),
        )

    async def login(
        self,
        request: LoginUserRequest,
        action: FromDishka[LoginUserAction],
    ) -> AuthResource:
        """Authenticate a user and return an access token.

        Args:
            request: Incoming HTTP request.
            action: Action to perform.

        Returns:
            A user and return an access token.
        """
        return AuthResource.from_result(
            await action.execute(
                email=request.email,
                password=request.password,
            ),
        )

    async def me(self, user: FromDishka[User]) -> UserResource:
        """Return the authenticated user.

        Args:
            user: User record.

        Returns:
            The authenticated user.
        """
        return UserResource.model_validate(user)

    async def logout(
        self,
        user: FromDishka[User],
        auth: FromDishka[Authenticator],
    ) -> None:
        """End the authenticated session.

        Args:
            user: User record.
            auth: Authentication configuration.
        """
        await auth.logout(user)
