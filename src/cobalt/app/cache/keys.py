"""Shared cache key builders.

This module implements the cache keys shared by the services
that read and invalidate cached values.
"""


def user_cache_key(user_id: int) -> str:
    """Return the cache key holding the snapshot of a user.

    Args:
        user_id: Identifier of the user.

    Returns:
        The cache key for the user's snapshot.
    """
    return f"user:{user_id}"
