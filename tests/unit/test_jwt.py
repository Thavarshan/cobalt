"""Tests for JSON Web Token handling."""

import pytest

from cobalt.app.auth.jwt import JwtService
from cobalt.app.exceptions import InvalidTokenError
from cobalt.config import Config


def test_encode_and_decode_round_trip(jwt_config: Config) -> None:
    """Issue a token and read its subject back."""
    service = JwtService(jwt_config)

    token, expires_in = service.encode(42)
    payload = service.decode(token)

    assert expires_in == 3600
    assert payload["sub"] == "42"
    assert payload["ver"] == 0
    assert payload["iss"] == "cobalt"


def test_decode_rejects_invalid_token(jwt_config: Config) -> None:
    """Reject tokens that are not signed correctly."""
    service = JwtService(jwt_config)

    with pytest.raises(InvalidTokenError):
        service.decode("not-a-real-token")


def test_decode_rejects_expired_token() -> None:
    """Reject tokens whose lifetime has already elapsed."""
    config = Config(
        {
            "auth": {
                "default": "api",
                "guards": {
                    "api": {
                        "secret": "test-secret-test-secret-test-secret",
                        "ttl": -1,
                    },
                },
            },
        },
    )
    service = JwtService(config)

    token, _ = service.encode(1)

    with pytest.raises(InvalidTokenError):
        service.decode(token)


def test_decode_rejects_unexpected_issuer(jwt_config: Config) -> None:
    """Reject tokens issued by a different application."""
    service = JwtService(jwt_config)
    token, _ = service.encode(1)
    other = Config(
        {
            "auth": {
                "default": "api",
                "guards": {
                    "api": {
                        "secret": "test-secret-test-secret-test-secret",
                        "issuer": "somewhere-else",
                    },
                },
            },
        },
    )

    with pytest.raises(InvalidTokenError):
        JwtService(other).decode(token)


def test_missing_secret_raises() -> None:
    """Refuse to build a signer without an application key."""
    config = Config(
        {
            "auth": {
                "default": "api",
                "guards": {"api": {"secret": ""}},
            },
        },
    )

    with pytest.raises(RuntimeError, match="key-generate"):
        JwtService(config)


def test_secret_falls_back_to_the_application_key() -> None:
    """Use ``app.key`` when the guard has no dedicated secret."""
    config = Config(
        {
            "app": {"key": "application-key"},
            "auth": {
                "default": "api",
                "guards": {"api": {"secret": ""}},
            },
        },
    )

    assert JwtService(config).secret == "application-key"
