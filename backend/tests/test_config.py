"""Configuration validation tests."""

import pytest
from app.core.config import DEFAULT_DATABASE_URL, Settings
from pydantic import ValidationError


def test_development_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in (
        "APP_NAME",
        "APP_VERSION",
        "API_V1_PREFIX",
        "ENVIRONMENT",
        "DEBUG",
        "DATABASE_URL",
        "JWT_SECRET_KEY",
        "JWT_ALGORITHM",
        "ACCESS_TOKEN_EXPIRE_MINUTES",
        "AUTH_RATE_LIMIT_ENABLED",
        "PUBLIC_APP_URL",
        "SMTP_HOST",
        "SMTP_FROM_EMAIL",
        "CORS_ORIGINS",
    ):
        monkeypatch.delenv(name, raising=False)

    settings = Settings(_env_file=None)

    assert settings.app_name == "ANDIKA"
    assert settings.environment == "development"
    assert settings.database_url == DEFAULT_DATABASE_URL
    assert settings.jwt_algorithm == "HS256"
    assert settings.access_token_expire_minutes == 15
    assert settings.auth_rate_limit_enabled is True
    assert settings.cors_origins == [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]


def test_postgres_url_is_normalized_to_psycopg() -> None:
    settings = Settings(
        database_url="postgresql://andika:andika@localhost:5432/andika",
    )

    assert settings.database_url == (
        "postgresql+psycopg://andika:andika@localhost:5432/andika"
    )


def test_cors_accepts_comma_separated_and_json_values() -> None:
    csv_settings = Settings(cors_origins="http://localhost:5173, http://127.0.0.1:5173")
    json_settings = Settings(cors_origins='["https://andika.example"]')

    assert csv_settings.cors_origins == [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]
    assert json_settings.cors_origins == ["https://andika.example"]


def test_super_admin_bootstrap_configuration_is_normalized_and_secret() -> None:
    settings = Settings(
        _env_file=None,
        bootstrap_super_admin=True,
        super_admin_email="  ADMIN@Example.com ",
        super_admin_username="  admin ",
        super_admin_full_name=" Admin User ",
        super_admin_password="UnloggedSecret123",
    )

    assert settings.super_admin_email == "admin@example.com"
    assert settings.super_admin_username == "admin"
    assert settings.super_admin_full_name == "Admin User"
    assert "UnloggedSecret123" not in repr(settings)


def test_empty_super_admin_settings_are_none_when_disabled() -> None:
    settings = Settings(
        _env_file=None,
        super_admin_email=" ",
        super_admin_username="",
        super_admin_full_name="",
        super_admin_password="",
    )

    assert settings.bootstrap_super_admin is False
    assert settings.super_admin_email is None
    assert settings.super_admin_username is None
    assert settings.super_admin_full_name is None
    assert settings.super_admin_password is None


def test_super_admin_bootstrap_rejects_missing_invalid_and_weak_values() -> None:
    supplied_secret = "MustNotAppear123"
    with pytest.raises(ValidationError, match="requires SUPER_ADMIN_EMAIL") as missing:
        Settings(
            _env_file=None,
            bootstrap_super_admin=True,
            super_admin_username="admin",
            super_admin_password=supplied_secret,
        )
    assert supplied_secret not in str(missing.value)

    with pytest.raises(ValidationError, match="valid email address"):
        Settings(
            _env_file=None,
            bootstrap_super_admin=True,
            super_admin_email="not-an-email",
            super_admin_username="admin",
            super_admin_password="StrongPassword123",
        )

    weak_password = "short-pass"
    with pytest.raises(ValidationError) as exc_info:
        Settings(
            _env_file=None,
            bootstrap_super_admin=True,
            super_admin_email="admin@example.com",
            super_admin_username="admin",
            super_admin_password=weak_password,
        )
    assert "at least 12 characters" in str(exc_info.value)
    assert weak_password not in str(exc_info.value)


def test_invalid_database_url_is_rejected() -> None:
    with pytest.raises(ValidationError):
        Settings(environment="development", database_url="sqlite:///andika.db")

    with pytest.raises(ValidationError, match="ALLOWED_HOSTS"):
        Settings(_env_file=None, allowed_hosts=42)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    "overrides",
    [
        {"jwt_secret_key": "short"},
        {"jwt_secret_key": "change-me-but-long-enough-to-pass-length"},
        {"debug": True},
        {"cors_origins": ["*"]},
        {"cors_origins": []},
        {"database_url": DEFAULT_DATABASE_URL},
        {
            "database_url": (
                "postgresql+psycopg://andika_app:password@db.internal:5432/andika"
            )
        },
        {
            "migration_database_url": (
                "postgresql+psycopg://andika_app:other-pass@db.internal:5432/andika"
            )
        },
    ],
)
def test_production_rejects_unsafe_configuration(overrides: dict[str, object]) -> None:
    values: dict[str, object] = {
        "environment": "production",
        "auth_provider": "supabase_hybrid",
        "debug": False,
        "jwt_secret_key": "a" * 48,
        "database_url": "postgresql+psycopg://andika_app:s3cure-pass@db.internal:5432/andika",
        "migration_database_url": "postgresql+psycopg://andika_migrator:separate-pass@db.internal:5432/andika",
        "cors_origins": ["https://andika.example"],
        "allowed_hosts": ["andika-api.onrender.com"],
        "storage_provider": "supabase",
        "supabase_url": "https://project.supabase.co",
        "supabase_anon_key": "a" * 40,
        "supabase_service_role_key": "s" * 48,
        "supabase_storage_bucket": "media",
    }
    values.update(overrides)

    with pytest.raises(ValidationError):
        Settings(**values)  # type: ignore[arg-type]


def test_production_accepts_explicit_configuration() -> None:
    settings = Settings(
        environment="production",
        auth_provider="supabase_hybrid",
        debug=False,
        jwt_secret_key="a" * 48,
        database_url="postgresql+psycopg://andika_app:s3cure-pass@db.internal:5432/andika",
        migration_database_url="postgresql+psycopg://andika_migrator:separate-pass@db.internal:5432/andika",
        cors_origins=["https://andika.example"],
        allowed_hosts=["andika-api.onrender.com"],
        storage_provider="supabase",
        supabase_url="https://project.supabase.co",
        supabase_anon_key="a" * 40,
        supabase_service_role_key="s" * 48,
        supabase_storage_bucket="media",
        refresh_cookie_samesite="none",
    )

    assert settings.is_production is True
    assert settings.database_url.startswith("postgresql+psycopg://")
    assert settings.storage_provider == "supabase"
    assert settings.auth_provider == "supabase_hybrid"
    assert settings.migration_database_url != settings.database_url
    assert settings.refresh_cookie_samesite == "none"


def test_production_accepts_database_url_as_migration_fallback() -> None:
    settings = Settings(
        _env_file=None,
        environment="production",
        auth_provider="supabase_hybrid",
        debug=False,
        jwt_secret_key="a" * 48,
        database_url="postgresql+psycopg://andika_app:s3cure-pass@db.internal:5432/andika",
        cors_origins=["https://andika.example"],
        allowed_hosts=["andika-api.onrender.com"],
        storage_provider="supabase",
        supabase_url="https://project.supabase.co",
        supabase_anon_key="a" * 40,
        supabase_service_role_key="s" * 48,
        supabase_storage_bucket="media",
        refresh_cookie_samesite="none",
    )

    assert settings.migration_database_url is None


def test_notification_worker_requires_its_own_production_database_url() -> None:
    worker_url = (
        "postgresql+psycopg://andika_notification_worker:worker-pass"
        "@db.internal:5432/andika"
    )
    settings = Settings(
        _env_file=None,
        environment="production",
        process_role="notification_worker",
        database_url=DEFAULT_DATABASE_URL,
        worker_database_url=worker_url,
    )

    assert settings.process_role == "notification_worker"
    assert settings.worker_database_url == worker_url

    with pytest.raises(ValidationError, match="WORKER_DATABASE_URL"):
        Settings(
            _env_file=None,
            environment="production",
            process_role="notification_worker",
            database_url=DEFAULT_DATABASE_URL,
        )


def test_supabase_storage_requires_credentials_and_private_delivery() -> None:
    with pytest.raises(ValidationError):
        Settings(storage_provider="supabase")

    with pytest.raises(ValidationError):
        Settings(
            storage_provider="supabase",
            supabase_url="https://project.supabase.co",
            supabase_service_role_key="service-role-key",
            supabase_storage_bucket="media",
            media_delivery="public",
        )
