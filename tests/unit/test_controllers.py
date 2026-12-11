"""Tests for HTTP controllers."""

from sqlalchemy.ext.asyncio import AsyncSession

from cobalt.app.http.controllers.user import UserController
from tests.unit.fakes import RecordingDispatcher, build_user_service


async def test_user_controller_index(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
) -> None:
    """Serialise every user into the collection resource."""
    service = build_user_service(session, dispatcher)
    await service.create(
        name="Ada",
        email="ada@example.com",
        password="password123",
    )

    resource = await UserController().index(service)

    assert len(resource.data) == 1
    assert resource.data[0].email == "ada@example.com"
