"""Email validation rule shared by HTTP request payloads.

This module implements the email validation rule shared by HTTP request
payloads.
"""

EMAIL_PATTERN = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
