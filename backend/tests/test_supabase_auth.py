"""Supabase Auth REST client tests."""

import json

import httpx
import pytest

from app.core.config import Settings
from app.services.supabase_auth import SupabaseAuthClient, SupabaseAuthError


def _settings() -> Settings:
    return Settings(
        _env_file=None,
        supabase_url="https://project.supabase.co",
        supabase_anon_key="public-anon-key",
        supabase_service_role_key="private-service-role-key",
        public_app_url="https://andika.example",
    )


def test_signup_uses_public_key_and_verification_redirect(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    requests: list[httpx.Request] = []
    real_client = httpx.Client

    def handle(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(
            200,
            json={"user": {"id": "8ca2fc1c-6cb2-46bb-92a5-98a1797c87fd"}},
        )

    monkeypatch.setattr(
        httpx,
        "Client",
        lambda **kwargs: real_client(transport=httpx.MockTransport(handle), **kwargs),
    )

    user = SupabaseAuthClient(_settings()).sign_up(
        email="writer@example.com",
        password="StrongPassword123",
        user_metadata={"username": "writer", "full_name": "A Writer"},
    )

    assert user["id"] == "8ca2fc1c-6cb2-46bb-92a5-98a1797c87fd"
    assert len(requests) == 1
    request = requests[0]
    assert request.url.path == "/auth/v1/signup"
    assert request.url.params["redirect_to"] == "https://andika.example/verify-email"
    assert request.headers["apikey"] == "public-anon-key"
    assert request.headers["authorization"] == "Bearer public-anon-key"
    assert json.loads(request.content)["data"]["username"] == "writer"


def test_admin_user_creation_keeps_service_key_server_side(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    requests: list[httpx.Request] = []
    real_client = httpx.Client

    def handle(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, json={"id": "8ca2fc1c-6cb2-46bb-92a5-98a1797c87fd"})

    monkeypatch.setattr(
        httpx,
        "Client",
        lambda **kwargs: real_client(transport=httpx.MockTransport(handle), **kwargs),
    )

    SupabaseAuthClient(_settings()).create_user(
        email="legacy@example.com",
        password="StrongPassword123",
        email_confirm=True,
        user_metadata={"username": "legacy", "full_name": None},
    )

    request = requests[0]
    assert request.url.path == "/auth/v1/admin/users"
    assert request.headers["apikey"] == "private-service-role-key"
    assert request.headers["authorization"] == "Bearer private-service-role-key"


def test_provider_error_exposes_only_a_stable_error_code(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    real_client = httpx.Client

    def handle(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            400,
            json={
                "error": "invalid_grant",
                "message": "private provider detail must not escape",
            },
        )

    monkeypatch.setattr(
        httpx,
        "Client",
        lambda **kwargs: real_client(transport=httpx.MockTransport(handle), **kwargs),
    )

    with pytest.raises(SupabaseAuthError) as error:
        SupabaseAuthClient(_settings()).sign_in(
            email="writer@example.com",
            password="wrong-password",
        )

    assert error.value.status_code == 400
    assert error.value.code == "invalid_grant"
    assert "private provider detail" not in str(error.value)
