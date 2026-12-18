"""Security utility tests."""

import uuid
from datetime import timedelta
from types import SimpleNamespace

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa

from app.core import security
from app.core.config import get_settings
from app.core.security import (
    InvalidTokenError,
    create_access_token,
    decode_access_token,
    get_token_subject,
    hash_password,
    verify_password,
)


def test_password_hash_is_not_reversible_plaintext() -> None:
    password = "correct horse battery"
    first_hash = hash_password(password)
    second_hash = hash_password(password)

    assert first_hash != password
    assert password not in first_hash
    assert first_hash.startswith("$argon2")
    assert first_hash != second_hash
    assert verify_password(password, first_hash) is True
    assert verify_password("wrong-password", first_hash) is False
    assert verify_password(password, "not-a-hash") is False


def test_password_rejects_empty_and_oversized_values() -> None:
    with pytest.raises(ValueError):
        hash_password("   ")
    with pytest.raises(ValueError):
        hash_password("x" * 1025)


def test_access_token_round_trip() -> None:
    token = create_access_token("author-1", additional_claims={"role": "author"})
    payload = decode_access_token(token)

    assert get_token_subject(token) == "author-1"
    assert payload["role"] == "author"
    assert payload["type"] == "access"
    assert isinstance(token, str)
    assert get_settings().jwt_secret_key not in token


def test_access_token_rejects_invalid_tokens() -> None:
    token = create_access_token("author-1")
    _header, _body, signature = token.split(".")
    replacement = "a" if not signature.endswith("a") else "b"
    tampered = f"{_header}.{_body}.{signature[:-1]}{replacement}"

    expired = create_access_token("author-1", expires_delta=timedelta(seconds=-30))

    with pytest.raises(InvalidTokenError):
        decode_access_token(tampered)
    with pytest.raises(InvalidTokenError):
        decode_access_token("")
    with pytest.raises(InvalidTokenError):
        decode_access_token(expired)


def test_access_token_rejects_wrong_type_and_algorithm() -> None:
    settings = get_settings()
    refresh_token = jwt.encode(
        {"sub": "author-1", "type": "refresh", "iat": 1, "exp": 4_102_444_800},
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )
    other_algorithm = jwt.encode(
        {"sub": "author-1", "type": "access", "iat": 1, "exp": 4_102_444_800},
        "x" * 64,
        algorithm="HS512",
    )

    with pytest.raises(InvalidTokenError):
        decode_access_token(refresh_token)
    with pytest.raises(InvalidTokenError):
        decode_access_token(other_algorithm)


def test_token_claims_cannot_override_reserved_fields() -> None:
    with pytest.raises(ValueError):
        create_access_token("author-1", additional_claims={"exp": 1, "sub": "other"})
    with pytest.raises(ValueError):
        create_access_token("   ")


def test_supabase_access_tokens_require_project_identity_and_user_role(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    project_url = "https://project.supabase.co"
    signing_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)

    class FakeJWKClient:
        def __init__(self, _url: str, *, cache_keys: bool) -> None:
            assert cache_keys is True

        def get_signing_key_from_jwt(self, _token: str) -> SimpleNamespace:
            return SimpleNamespace(key=signing_key.public_key())

    monkeypatch.setattr(security.jwt, "PyJWKClient", FakeJWKClient)
    monkeypatch.setattr(
        security,
        "_supabase_jwks_clients",
        {},
    )
    monkeypatch.setattr(
        security,
        "get_settings",
        lambda: SimpleNamespace(supabase_url=project_url),
    )

    def token(**overrides: object) -> str:
        payload: dict[str, object] = {
            "sub": str(uuid.uuid4()),
            "aud": "authenticated",
            "iss": f"{project_url}/auth/v1",
            "role": "authenticated",
            "iat": 1_700_000_000,
            "exp": 4_102_444_800,
        }
        payload.update(overrides)
        return jwt.encode(payload, signing_key, algorithm="RS256")

    verified = security.decode_supabase_access_token(token())
    assert verified["role"] == "authenticated"

    for invalid_token in (
        token(role="service_role"),
        token(aud="anon"),
        token(iss="https://attacker.example/auth/v1"),
        token(sub="not-a-uuid"),
    ):
        with pytest.raises(InvalidTokenError):
            security.decode_supabase_access_token(invalid_token)
