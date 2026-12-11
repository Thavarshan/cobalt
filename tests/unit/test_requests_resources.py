"""Tests for request payloads and API resources."""

from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from cobalt.app.auth.result import AuthResult
from cobalt.app.http.requests.delete_user import DeleteUserRequest
from cobalt.app.http.requests.login_user import LoginUserRequest
from cobalt.app.http.requests.store_user import StoreUserRequest
from cobalt.app.http.requests.update_user import UpdateUserRequest
from cobalt.app.http.resources.auth import AuthResource
from cobalt.app.http.resources.user import UserResource
from cobalt.app.http.resources.users import UsersResource
from cobalt.app.models.user import User


def build_user() -> User:
    """Build an unsaved user for resource tests."""
    return User(
        id=1,
        name="Ada",
        email="ada@example.com",
        password="hash",
        created_at=datetime.now(UTC),
    )


@pytest.mark.parametrize(
    "payload",
    [
        {"name": "", "email": "ada@example.com", "password": "password123"},
        {"name": "Ada", "email": "invalid", "password": "password123"},
        {"name": "Ada", "email": "ada@example.com", "password": "short"},
    ],
)
def test_store_user_request_rejects_invalid_payloads(
    payload: dict[str, str],
) -> None:
    """Reject invalid registration payloads."""
    with pytest.raises(ValidationError):
        StoreUserRequest(**payload)


def test_update_user_request_defaults_to_none() -> None:
    """Allow partial updates."""
    request = UpdateUserRequest()

    assert request.name is None
    assert request.email is None
    assert request.password is None


def test_login_user_request() -> None:
    """Accept a valid login payload."""
    request = LoginUserRequest(
        email="ada@example.com",
        password="password123",
    )

    assert request.email == "ada@example.com"


def test_delete_user_request_requires_positive_id() -> None:
    """Require a positive identifier."""
    assert DeleteUserRequest(id=1).id == 1
    with pytest.raises(ValidationError):
        DeleteUserRequest(id=0)


def test_user_resource_from_model() -> None:
    """Serialise a user model without its password."""
    resource = UserResource.model_validate(build_user())

    assert resource.id == 1
    assert resource.name == "Ada"
    assert "password" not in resource.model_dump()


def test_users_resource() -> None:
    """Serialise a collection of users."""
    resource = UsersResource(data=[UserResource.model_validate(build_user())])

    assert len(resource.data) == 1
    assert resource.data[0].email == "ada@example.com"


def test_auth_resource_from_result() -> None:
    """Serialise an authentication result."""
    result = AuthResult(user=build_user(), token="token-value", expires_in=3600)

    resource = AuthResource.from_result(result)

    assert resource.token == "token-value"
    assert resource.token_type == "Bearer"
    assert resource.expires_in == 3600
    assert resource.user.email == "ada@example.com"
