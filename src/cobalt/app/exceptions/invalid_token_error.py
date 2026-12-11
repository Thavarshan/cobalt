"""Invalid token exception."""

from cobalt.app.exceptions.authentication_error import AuthenticationError


class InvalidTokenError(AuthenticationError):
    """Raised when an authentication token cannot be verified."""

    def __init__(self) -> None:
        """Build the invalid-token error."""
        super().__init__()
