"""Base HTTP controller.

This module implements the base HTTP controller.
"""

from cobalt.app.concerns import AuthorizesRequests


class Controller(AuthorizesRequests):
    """Base controller shared by HTTP controllers.

    This class is the base controller shared by HTTP controllers.
    """
