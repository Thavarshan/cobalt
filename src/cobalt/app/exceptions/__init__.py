"""Application exceptions.

This module implements the application exceptions.
"""

from cobalt.app.exceptions.application_error import ApplicationError
from cobalt.app.exceptions.authentication_error import AuthenticationError
from cobalt.app.exceptions.email_already_registered_error import (
    EmailAlreadyRegisteredError,
)
from cobalt.app.exceptions.forbidden_error import ForbiddenError
from cobalt.app.exceptions.invalid_credentials_error import (
    InvalidCredentialsError,
)
from cobalt.app.exceptions.invalid_job_error import InvalidJobError
from cobalt.app.exceptions.invalid_model_error import InvalidModelError
from cobalt.app.exceptions.invalid_token_error import InvalidTokenError
from cobalt.app.exceptions.too_many_requests_error import (
    TooManyRequestsError,
)
from cobalt.app.exceptions.user_not_found_error import UserNotFoundError
from cobalt.app.exceptions.workflow_run_not_found_error import (
    WorkflowRunNotFoundError,
)

__all__ = [
    "ApplicationError",
    "AuthenticationError",
    "EmailAlreadyRegisteredError",
    "ForbiddenError",
    "InvalidCredentialsError",
    "InvalidJobError",
    "InvalidModelError",
    "InvalidTokenError",
    "TooManyRequestsError",
    "UserNotFoundError",
    "WorkflowRunNotFoundError",
]
