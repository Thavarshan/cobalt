"""Request authorization concern for controllers."""

from typing import Any

from cobalt.app.exceptions import ForbiddenError


class AuthorizesRequests:
    """Authorize actions through a policy, as Laravel controllers do."""

    policy: Any

    def authorize(self, action: str, *args: Any) -> None:
        """Raise ``ForbiddenError`` unless the policy allows ``action``."""
        if not getattr(self.policy, action)(*args):
            raise ForbiddenError
