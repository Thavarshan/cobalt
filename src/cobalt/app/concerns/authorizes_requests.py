"""Request authorization concern for controllers.

This module implements the request authorization concern for controllers.
"""

from typing import Any

from cobalt.app.exceptions import ForbiddenError


class AuthorizesRequests:
    """Authorize actions through a policy, as Laravel controllers do.

    Attributes:
        policy: Any supplied by the caller.
    """

    policy: Any

    def authorize(self, action: str, *args: Any) -> None:
        """Raise ``ForbiddenError`` unless the policy allows ``action``.

        Args:
            action: Action to perform.
            args: Positional arguments passed through.
        """
        if not getattr(self.policy, action)(*args):
            raise ForbiddenError
