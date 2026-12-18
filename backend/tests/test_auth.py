"""Authentication, recovery, and authorization tests."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.core.dependencies import get_current_admin, get_current_author
from app.core.security import (
    InvalidTokenError,
    create_access_token,
    hash_opaque_token,
    verify_password,
)
from app.database.session import get_session_factory
from app.main import app
from app.models.auth_session import AuthSession
from app.models.auth_token import EmailVerificationToken, PasswordResetToken
from app.models.user import User, UserRole
from app.services.email_service import EmailService, get_email_service
from tests.mail import RecordingEmailService

PASSWORD = "Sup3rSecret12"
NEW_PASSWORD = "AnotherSecret34"


def _register(
    client: TestClient,
    *,
    username: str = "Ada",
    email: str = "ada@example.com",
    password: str = PASSWORD,
    extra: dict[str, object] | None = None,
) -> object:
    payload: dict[str, object] = {
        "username": username,
        "email": email,
        "password": password,
        "password_confirm": password,
        "full_name": "Ada Lovelace",
    }
    if extra:
        payload.update(extra)
    return client.post("/api/v1/auth/register", json=payload)


def _login(
    client: TestClient, *, email: str = "ada@example.com", password: str = PASSWORD
) -> object:
    return client.post(
        "/api/v1/auth/login", json={"email": email, "password": password}
    )


def _mailbox(client: TestClient) -> RecordingEmailService:
    mailbox = client.mailbox  # type: ignore[attr-defined]
    assert isinstance(mailbox, RecordingEmailService)
    return mailbox


def _token_from(body: str) -> str:
    return body.split("#token=", 1)[1].split()[0].strip()


def _latest(client: TestClient, template: str) -> dict[str, str]:
    matches = [
        message
        for message in _mailbox(client).messages
        if message["template"] == template
    ]
    assert matches
    return matches[-1]


def _auth(access_token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {access_token}"}


class FakeSupabaseAuthClient:
    def __init__(self, auth_id: uuid.UUID) -> None:
        self.auth_id = auth_id
        self.created_users: list[dict[str, object]] = []
        self.signed_out: list[str] = []
        self.recovery_requests: list[str] = []
        self.recovery_verifications: list[str] = []
        self.email_verifications: list[str] = []
        self.password_updates: list[str] = []

    def sign_up(self, **_kwargs: object) -> dict[str, object]:
        return {"id": str(self.auth_id)}

    def create_user(self, **kwargs: object) -> dict[str, object]:
        self.created_users.append(kwargs)
        return {"id": str(self.auth_id)}

    def sign_in(self, **_kwargs: object) -> dict[str, object]:
        return {
            "access_token": "supabase-access-token",
            "refresh_token": "supabase-refresh-token",
            "expires_in": 900,
            "user": {"id": str(self.auth_id)},
        }

    def refresh_session(self, **_kwargs: object) -> dict[str, object]:
        return self.sign_in()

    def sign_out(self, *, access_token: str) -> None:
        self.signed_out.append(access_token)

    def recover_password(self, *, email: str) -> None:
        self.recovery_requests.append(email)

    def resend_signup(self, *, email: str) -> None:
        self.recovery_requests.append(email)

    def verify_email(self, *, token_hash: str) -> dict[str, object]:
        self.email_verifications.append(token_hash)
        return {"user": {"id": str(self.auth_id)}, "token_hash": token_hash}

    def verify_recovery(self, *, token_hash: str) -> dict[str, object]:
        self.recovery_verifications.append(token_hash)
        return {"access_token": "supabase-access-token-from-recovery"}

    def update_password(self, *, access_token: str, password: str) -> None:
        self.password_updates.append(f"{access_token}:{password}")


def _configure_hybrid_auth(
    monkeypatch: pytest.MonkeyPatch,
    provider: FakeSupabaseAuthClient,
) -> None:
    monkeypatch.setenv("AUTH_PROVIDER", "supabase_hybrid")
    monkeypatch.setenv("SUPABASE_URL", "https://project.supabase.co")
    monkeypatch.setenv("SUPABASE_ANON_KEY", "a" * 40)
    monkeypatch.setenv("SUPABASE_SERVICE_ROLE_KEY", "s" * 48)
    get_settings.cache_clear()
    monkeypatch.setattr(
        "app.services.auth_service.get_supabase_auth_client",
        lambda: provider,
    )


def test_register_creates_reader_without_password_hash(client: TestClient) -> None:
    response = _register(client)

    assert response.status_code == 201
    body = response.json()
    assert body["username"] == "Ada"
    assert body["email"] == "ada@example.com"
    assert body["role"] == "reader"
    assert body["is_verified"] is False
    assert "hashed_password" not in body
    assert "password" not in body
    message = _latest(client, "email_verification")
    assert "#token=" in message["body"]
    assert "?token=" not in message["body"]


def test_hybrid_registration_creates_supabase_identity_and_profile(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    provider = FakeSupabaseAuthClient(uuid.uuid4())
    _configure_hybrid_auth(monkeypatch, provider)

    response = _register(client)

    assert response.status_code == 201
    database = get_session_factory()()
    try:
        user = database.query(User).one()
        assert user.supabase_auth_id == provider.auth_id
        assert user.is_verified is False
        assert user.hashed_password != PASSWORD
        assert user.role == UserRole.READER
    finally:
        database.close()


def test_register_rejects_admin_role_and_duplicates(client: TestClient) -> None:
    created = _register(client)
    assert created.status_code == 201

    privileged = _register(
        client,
        username="Grace",
        email="grace@example.com",
        extra={"role": "administrator"},
    )
    assert privileged.status_code == 422

    duplicate_email = _register(client, username="Other", email="ADA@example.com")
    assert duplicate_email.status_code == 409
    assert (
        duplicate_email.json()["error"]["message"]
        == "That email address is already in use."
    )

    duplicate_username = _register(client, username="ada", email="other@example.com")
    assert duplicate_username.status_code == 409
    assert (
        duplicate_username.json()["error"]["message"]
        == "That username is already in use."
    )


@pytest.mark.parametrize(
    ("payload", "status_code"),
    [
        (
            {
                "username": "Ada",
                "email": "not-an-email",
                "password": PASSWORD,
                "password_confirm": PASSWORD,
            },
            422,
        ),
        (
            {
                "username": "Ada",
                "email": "ada@example.com",
                "password": "short1",
                "password_confirm": "short1",
            },
            422,
        ),
        (
            {
                "username": "Ada",
                "email": "ada@example.com",
                "password": PASSWORD,
                "password_confirm": "Sup3rSecret13",
            },
            422,
        ),
    ],
)
def test_register_rejects_invalid_input(
    client: TestClient,
    payload: dict[str, str],
    status_code: int,
) -> None:
    response = client.post("/api/v1/auth/register", json=payload)

    assert response.status_code == status_code
    assert PASSWORD not in response.text
    assert "short1" not in response.text


def test_login_unknown_email_and_wrong_password_match(client: TestClient) -> None:
    _register(client)
    unknown = _login(client, email="missing@example.com")
    wrong = _login(client, password="WrongPassword99")

    assert unknown.status_code == 401
    assert wrong.status_code == 401
    assert unknown.json() == wrong.json()
    assert unknown.json()["error"]["message"] == "Invalid email or password."


def test_hybrid_login_migrates_a_legacy_user_only_after_valid_password(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _register(client)
    database = get_session_factory()()
    try:
        user = database.query(User).one()
        user.is_verified = True
        database.commit()
        profile_id = user.id
    finally:
        database.close()
    provider = FakeSupabaseAuthClient(uuid.uuid4())
    _configure_hybrid_auth(monkeypatch, provider)

    invalid = _login(client, password="WrongPassword99")
    assert invalid.status_code == 401
    assert provider.created_users == []

    logged_in = _login(client)
    assert logged_in.status_code == 200
    assert logged_in.json()["access_token"] == "supabase-access-token"
    assert logged_in.json()["user"]["id"] == str(profile_id)
    assert provider.created_users[0]["email_confirm"] is True
    database = get_session_factory()()
    try:
        user = database.query(User).one()
        assert user.id == profile_id
        assert user.supabase_auth_id == provider.auth_id
    finally:
        database.close()


def test_hybrid_supabase_refresh_and_logout_use_provider_tokens(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _register(client)
    provider = FakeSupabaseAuthClient(uuid.uuid4())
    database = get_session_factory()()
    try:
        user = database.query(User).one()
        user.supabase_auth_id = provider.auth_id
        database.commit()
    finally:
        database.close()
    _configure_hybrid_auth(monkeypatch, provider)
    from app.core import dependencies, security

    def decode_payload(_token: str) -> dict[str, str]:
        return {"sub": str(provider.auth_id), "role": "authenticated"}

    monkeypatch.setattr(dependencies, "decode_supabase_access_token", decode_payload)
    monkeypatch.setattr(security, "decode_supabase_access_token", decode_payload)
    monkeypatch.setattr(
        "app.services.auth_service.decode_supabase_access_token",
        decode_payload,
    )

    refreshed = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": "old-supabase-refresh-token"},
    )
    assert refreshed.status_code == 200
    assert refreshed.json()["refresh_token"] == "supabase-refresh-token"

    logged_out = client.post(
        "/api/v1/auth/logout",
        headers=_auth("supabase-access-token"),
        json={"refresh_token": "supabase-refresh-token"},
    )
    assert logged_out.status_code == 204
    assert provider.signed_out == ["supabase-access-token"]


def test_hybrid_password_recovery_verification_and_reset_use_supabase(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _register(client)
    provider = FakeSupabaseAuthClient(uuid.uuid4())
    database = get_session_factory()()
    try:
        user = database.query(User).one()
        user.supabase_auth_id = provider.auth_id
        profile_id = user.id
        database.commit()
    finally:
        database.close()
    _configure_hybrid_auth(monkeypatch, provider)
    from app.services import auth_service

    def decode_payload(token: str) -> dict[str, str]:
        if token in {
            "opaque-supabase-recovery-token-hash",
            "opaque-email-confirmation-token-hash",
        }:
            raise InvalidTokenError()
        return {"sub": str(provider.auth_id), "role": "authenticated"}

    monkeypatch.setattr(auth_service, "decode_supabase_access_token", decode_payload)

    requested = client.post(
        "/api/v1/auth/forgot-password",
        json={"email": "ada@example.com"},
    )
    assert requested.status_code == 200
    assert provider.recovery_requests == ["ada@example.com"]
    assert "message has been sent" in requested.json()["message"]

    verified = client.post(
        "/api/v1/auth/verify-email",
        json={"token": "supabase-access-token-for-verification"},
    )
    assert verified.status_code == 200
    assert verified.json()["is_verified"] is True
    verified_from_hash = client.post(
        "/api/v1/auth/verify-email",
        json={"token": "opaque-email-confirmation-token-hash"},
    )
    assert verified_from_hash.status_code == 200
    assert provider.email_verifications == ["opaque-email-confirmation-token-hash"]

    reset = client.post(
        "/api/v1/auth/reset-password",
        json={
            "token": "opaque-supabase-recovery-token-hash",
            "password": NEW_PASSWORD,
        },
    )
    assert reset.status_code == 200
    assert provider.recovery_verifications == [
        "opaque-supabase-recovery-token-hash"
    ]
    assert provider.password_updates == [
        f"supabase-access-token-from-recovery:{NEW_PASSWORD}"
    ]
    database = get_session_factory()()
    try:
        user = database.get(User, profile_id)
        assert user is not None
        assert user.is_verified is True
        assert verify_password(NEW_PASSWORD, user.hashed_password)
    finally:
        database.close()


def test_login_rejects_inactive_account_with_the_same_message(
    client: TestClient,
) -> None:
    _register(client)
    database = get_session_factory()()
    try:
        user = database.query(User).one()
        user.is_active = False
        database.commit()
    finally:
        database.close()

    inactive = _login(client)
    wrong = _login(client, email="missing@example.com", password="WrongPassword99")

    assert inactive.status_code == 401
    assert inactive.json() == wrong.json()


def test_login_refresh_logout_and_protected_profile(client: TestClient) -> None:
    _register(client)
    logged_in = _login(client)
    assert logged_in.status_code == 200
    body = logged_in.json()
    assert body["token_type"] == "bearer"
    assert body["expires_in"] == 900
    assert "hashed_password" not in body["user"]
    first_refresh = body["refresh_token"]

    me = client.get("/api/v1/users/me", headers=_auth(body["access_token"]))
    assert me.status_code == 200
    assert me.json()["last_login_at"] is not None

    anonymous = client.get("/api/v1/users/me")
    assert anonymous.status_code == 401

    rotated = client.post("/api/v1/auth/refresh", json={"refresh_token": first_refresh})
    assert rotated.status_code == 200
    second_refresh = rotated.json()["refresh_token"]
    assert second_refresh != first_refresh

    reused = client.post("/api/v1/auth/refresh", json={"refresh_token": first_refresh})
    assert reused.status_code == 401
    family_revoked = client.post(
        "/api/v1/auth/refresh", json={"refresh_token": second_refresh}
    )
    assert family_revoked.status_code == 401

    database = get_session_factory()()
    try:
        stored = database.query(AuthSession).all()
        assert stored
        assert all(row.token_hash != first_refresh for row in stored)
        assert any(row.token_hash == hash_opaque_token(first_refresh) for row in stored)
    finally:
        database.close()


def test_cookie_refresh_requires_an_allowed_browser_origin(client: TestClient) -> None:
    _register(client)
    _login(client)

    denied = client.post("/api/v1/auth/refresh")
    allowed = client.post(
        "/api/v1/auth/refresh",
        headers={"Origin": "http://localhost:5173"},
    )

    assert denied.status_code == 403
    assert allowed.status_code == 200


def test_logout_revokes_the_refresh_session(client: TestClient) -> None:
    _register(client)
    logged_in = _login(client)
    access_token = logged_in.json()["access_token"]
    refresh_token = logged_in.json()["refresh_token"]

    logout = client.post(
        "/api/v1/auth/logout",
        headers=_auth(access_token),
        json={"refresh_token": refresh_token},
    )
    assert logout.status_code == 204

    profile = client.get("/api/v1/users/me", headers=_auth(access_token))
    refreshed = client.post(
        "/api/v1/auth/refresh", json={"refresh_token": refresh_token}
    )
    assert profile.status_code == 401
    assert refreshed.status_code == 401


def test_expired_access_token_is_rejected(client: TestClient) -> None:
    _register(client)
    logged_in = _login(client)
    expired = create_access_token(
        logged_in.json()["user"]["id"],
        expires_delta=timedelta(seconds=-30),
        additional_claims={"sid": str(uuid.uuid4())},
    )

    response = client.get("/api/v1/users/me", headers=_auth(expired))

    assert response.status_code == 401


def test_supabase_identity_resolves_linked_profile(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _register(client)
    supabase_auth_id = uuid.uuid4()
    database = get_session_factory()()
    try:
        user = database.query(User).one()
        user.supabase_auth_id = supabase_auth_id
        database.commit()
        profile_id = user.id
    finally:
        database.close()

    monkeypatch.setenv("AUTH_PROVIDER", "supabase_hybrid")
    monkeypatch.setenv("SUPABASE_URL", "https://project.supabase.co")
    monkeypatch.setenv("SUPABASE_ANON_KEY", "a" * 40)
    monkeypatch.setenv("SUPABASE_SERVICE_ROLE_KEY", "s" * 48)
    from app.core.config import get_settings

    get_settings.cache_clear()
    monkeypatch.setattr(
        "app.core.dependencies.decode_supabase_access_token",
        lambda _token: {"sub": str(supabase_auth_id), "role": "authenticated"},
    )

    response = client.get(
        "/api/v1/users/me",
        headers=_auth("verified-supabase-token"),
    )

    assert response.status_code == 200
    assert response.json()["id"] == str(profile_id)


def test_supabase_identity_without_a_linked_profile_is_rejected(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("AUTH_PROVIDER", "supabase_hybrid")
    monkeypatch.setenv("SUPABASE_URL", "https://project.supabase.co")
    monkeypatch.setenv("SUPABASE_ANON_KEY", "a" * 40)
    monkeypatch.setenv("SUPABASE_SERVICE_ROLE_KEY", "s" * 48)
    from app.core.config import get_settings

    get_settings.cache_clear()
    monkeypatch.setattr(
        "app.core.dependencies.decode_supabase_access_token",
        lambda _token: {"sub": str(uuid.uuid4()), "role": "authenticated"},
    )

    response = client.get(
        "/api/v1/users/me",
        headers=_auth("verified-supabase-token"),
    )

    assert response.status_code == 401


def test_profile_update_rejects_role_changes(client: TestClient) -> None:
    _register(client)
    access_token = _login(client).json()["access_token"]
    headers = _auth(access_token)

    forbidden = client.patch(
        "/api/v1/users/me", headers=headers, json={"role": "administrator"}
    )
    assert forbidden.status_code == 422

    updated = client.patch(
        "/api/v1/users/me",
        headers=headers,
        json={"full_name": "Ada King", "bio": "Mathematician", "username": "AdaKing"},
    )
    assert updated.status_code == 200
    assert updated.json()["full_name"] == "Ada King"
    assert updated.json()["username"] == "AdaKing"
    assert updated.json()["role"] == "reader"


def test_forgot_password_response_is_identical_and_reset_works(
    client: TestClient,
) -> None:
    _register(client)
    known = client.post(
        "/api/v1/auth/forgot-password", json={"email": "ada@example.com"}
    )
    unknown = client.post(
        "/api/v1/auth/forgot-password", json={"email": "missing@example.com"}
    )

    assert known.status_code == 200
    assert known.json() == unknown.json()
    message = _latest(client, "password_reset")
    assert "#token=" in message["body"]
    assert "?token=" not in message["body"]
    token = _token_from(message["body"])

    database = get_session_factory()()
    try:
        record = database.query(PasswordResetToken).one()
        assert record.token_hash == hash_opaque_token(token)
        assert record.token_hash != token
        record.expires_at = datetime.now(UTC) - timedelta(minutes=1)
        database.commit()
    finally:
        database.close()

    expired = client.post(
        "/api/v1/auth/reset-password",
        json={"token": token, "password": NEW_PASSWORD},
    )
    assert expired.status_code == 400

    client.post("/api/v1/auth/forgot-password", json={"email": "ada@example.com"})
    fresh = _token_from(_latest(client, "password_reset")["body"])
    reset = client.post(
        "/api/v1/auth/reset-password",
        json={"token": fresh, "password": NEW_PASSWORD},
    )
    assert reset.status_code == 200
    reused = client.post(
        "/api/v1/auth/reset-password",
        json={"token": fresh, "password": "YetAnotherSecret56"},
    )
    assert reused.status_code == 400

    old_login = _login(client, password=PASSWORD)
    new_login = _login(client, password=NEW_PASSWORD)
    assert old_login.status_code == 401
    assert new_login.status_code == 200


def test_password_reset_revokes_existing_sessions(client: TestClient) -> None:
    _register(client)
    logged_in = _login(client)
    access_token = logged_in.json()["access_token"]
    refresh_token = logged_in.json()["refresh_token"]
    client.post("/api/v1/auth/forgot-password", json={"email": "ada@example.com"})
    token = _token_from(_latest(client, "password_reset")["body"])

    reset = client.post(
        "/api/v1/auth/reset-password",
        json={"token": token, "password": NEW_PASSWORD},
    )
    assert reset.status_code == 200
    assert (
        client.get("/api/v1/users/me", headers=_auth(access_token)).status_code == 401
    )
    assert (
        client.post(
            "/api/v1/auth/refresh", json={"refresh_token": refresh_token}
        ).status_code
        == 401
    )


def test_email_verification_and_resend_cooldown(client: TestClient) -> None:
    _register(client)
    first = _token_from(_latest(client, "email_verification")["body"])
    resent = client.post(
        "/api/v1/auth/resend-verification", json={"email": "missing@example.com"}
    )
    existing = client.post(
        "/api/v1/auth/resend-verification", json={"email": "ada@example.com"}
    )
    assert resent.json() == existing.json()
    assert (
        len(
            [
                item
                for item in _mailbox(client).messages
                if item["template"] == "email_verification"
            ]
        )
        == 1
    )

    database = get_session_factory()()
    try:
        record = database.query(EmailVerificationToken).one()
        record.created_at = datetime.now(UTC) - timedelta(minutes=5)
        database.commit()
    finally:
        database.close()

    client.post("/api/v1/auth/resend-verification", json={"email": "ada@example.com"})
    second = _token_from(_latest(client, "email_verification")["body"])
    assert second != first
    stale = client.post("/api/v1/auth/verify-email", json={"token": first})
    verified = client.post("/api/v1/auth/verify-email", json={"token": second})
    replay = client.post("/api/v1/auth/verify-email", json={"token": second})

    assert stale.status_code == 400
    assert verified.status_code == 200
    assert verified.json()["is_verified"] is True
    assert replay.status_code == 400


def test_forgot_password_does_not_claim_delivery_without_smtp(
    client: TestClient,
) -> None:
    from app.core.config import get_settings

    _register(client)
    app.dependency_overrides[get_email_service] = lambda: EmailService(get_settings())
    known = client.post(
        "/api/v1/auth/forgot-password", json={"email": "ada@example.com"}
    )
    unknown = client.post(
        "/api/v1/auth/forgot-password", json={"email": "missing@example.com"}
    )

    assert known.status_code == 200
    assert known.json() == unknown.json()
    assert "not configured" in known.json()["message"]
    assert "has been sent" not in known.json()["message"]


def test_development_outbox_saves_a_copy_without_claiming_delivery(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: object,
) -> None:
    from pathlib import Path

    from app.core.config import get_settings
    from app.services.email_service import EmailStatus

    assert isinstance(tmp_path, Path)

    settings = get_settings().model_copy(update={"environment": "development"})
    mail = EmailService(settings)
    monkeypatch.setattr(mail, "_outbox_directory", lambda: tmp_path)

    result = mail.send_password_reset(
        recipient="ada@example.com",
        token="reset-token",
        expires_at=datetime.now(UTC),
    )
    saved = list(tmp_path.glob("*.txt"))

    assert mail.can_deliver is False
    assert result.status is EmailStatus.NOT_CONFIGURED
    assert len(saved) == 1
    contents = saved[0].read_text(encoding="utf-8")
    assert "#token=reset-token" in contents
    assert "?token=" not in contents


def test_role_dependencies_reject_readers_and_allow_admins() -> None:
    reader = User(
        username="Ada",
        username_key="ada",
        email="ada@example.com",
        hashed_password="hashed",
        role=UserRole.READER,
        is_active=True,
        is_verified=True,
    )
    with pytest.raises(HTTPException) as denied:
        get_current_author(reader)
    assert denied.value.status_code == 403

    reader.role = UserRole.AUTHOR
    reader.is_verified = False
    assert get_current_author(reader) is reader

    reader.role = UserRole.ADMIN
    assert get_current_author(reader) is reader
    assert get_current_admin(reader) is reader

    reader.role = UserRole.AUTHOR
    with pytest.raises(HTTPException) as not_admin:
        get_current_admin(reader)
    assert not_admin.value.status_code == 403


def test_login_rate_limit(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    from app.core import rate_limit
    from app.core.config import get_settings

    settings = get_settings().model_copy(update={"auth_rate_limit_enabled": True})
    app.dependency_overrides[get_settings] = lambda: settings
    monkeypatch.setattr(rate_limit._login, "limit", 1)
    rate_limit._login.reset()
    payload = {"email": "ada@example.com", "password": "WrongPassword99"}
    first = client.post("/api/v1/auth/login", json=payload)
    second = client.post("/api/v1/auth/login", json=payload)

    assert first.status_code == 401
    assert second.status_code == 429
    assert second.json()["error"]["code"] == "too_many_requests"
    assert second.headers["retry-after"].isdigit()


def test_openapi_lists_auth_routes(client: TestClient) -> None:
    response = client.get("/api/v1/openapi.json")

    assert response.status_code == 200
    paths = response.json()["paths"]
    assert "/api/v1/auth/register" in paths
    assert "429" in paths["/api/v1/auth/register"]["post"]["responses"]
    assert "/api/v1/auth/login" in paths
    assert "/api/v1/auth/refresh" in paths
    assert "/api/v1/auth/logout" in paths
    assert "/api/v1/auth/forgot-password" in paths
    assert "/api/v1/auth/reset-password" in paths
    assert "/api/v1/auth/verify-email" in paths
    assert "/api/v1/users/me" in paths
