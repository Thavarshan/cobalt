"""Base HTTP controller."""

from cobalt.app.concerns import AuthorizesRequests


class Controller(AuthorizesRequests):
    """Base controller shared by HTTP controllers."""
