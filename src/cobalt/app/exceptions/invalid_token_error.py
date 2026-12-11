"""Invalid token exception.

This module implements the invalid token exception.
"""

from cobalt.app.exceptions.authentication_error import AuthenticationError


class InvalidTokenError(AuthenticationError):
    """Raised when an authentication token cannot be verified.

    Instances are raised when an authentication token cannot be verified.
    """

    def __init__(self) -> None:
        """Build the invalid-token error.

        The invalid-token error is built.
        """
        super().__init__()
