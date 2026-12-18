"""Tests for the one-time super administrator bootstrap."""

from __future__ import annotations

import logging

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.core.config import Settings
from app.core.security import hash_password, verify_password
from app.database.session import get_session_factory
from app.models.post import Post, PostStatus
from app.models.user import User, UserRole
from app.services.bootstrap_service import ensure_super_admin


def _settings(**overrides: object) -> Settings:
    values: dict[str, object] = {
        "bootstrap_super_admin": True,
        "super_admin_email": "ADMIN@example.com",
        "super_admin_username": "admin",
        "super_admin_full_name": "Admin User",
        "super_admin_password": "StrongBootstrap123",
    }
    values.update(overrides)
    return Settings(_env_file=None, **values)  # type: ignore[arg-type]


def test_bootstrap_creates_verified_active_administrator(
    client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO, logger="app.services.bootstrap_service")
    with get_session_factory()() as session:
        user = ensure_super_admin(session, _settings())
        assert user is not None
        articles = session.scalars(
            select(Post).where(Post.author_id == user.id).order_by(Post.title)
        ).all()
        session.commit()

    assert user is not None
    assert user.email == "admin@example.com"
    assert user.username_key == "admin"
    assert user.full_name == "Admin User"
    assert user.role is UserRole.SUPER_ADMIN
    assert user.is_active is True
    assert user.is_verified is True
    assert verify_password("StrongBootstrap123", user.hashed_password)
    assert len(articles) == 10
    assert all(article.status is PostStatus.PUBLISHED for article in articles)
    assert all(article.content.strip() and article.published_at for article in articles)
    assert all(article.featured_image for article in articles)
    assert sum(article.is_featured for article in articles) == 3
    assert "Super admin ensured for admin@example.com" in caplog.text
    assert "StrongBootstrap123" not in caplog.text


def test_bootstrap_is_idempotent(client: TestClient) -> None:
    settings = _settings()
    with get_session_factory()() as session:
        first = ensure_super_admin(session, settings)
        session.commit()
        original_hash = first.hashed_password if first is not None else None
        first_id = first.id if first is not None else None

        second = ensure_super_admin(session, settings)
        session.commit()

    assert first_id is not None
    assert second is not None
    assert second.id == first_id
    assert second.hashed_password == original_hash


def test_bootstrap_promotes_existing_user_without_changing_password(
    client: TestClient,
) -> None:
    original_hash = hash_password("ExistingPassword123")
    with get_session_factory()() as session:
        user = User(
            username="admin",
            username_key="admin",
            email="admin@example.com",
            hashed_password=original_hash,
            role=UserRole.READER,
            is_active=False,
            is_verified=False,
        )
        session.add(user)
        session.commit()

        promoted = ensure_super_admin(session, _settings())
        session.commit()

    assert promoted is not None
    assert promoted.id == user.id
    assert promoted.hashed_password == original_hash
    assert promoted.role is UserRole.SUPER_ADMIN
    assert promoted.is_active is True
    assert promoted.is_verified is True


def test_bootstrap_does_nothing_when_disabled(client: TestClient) -> None:
    with get_session_factory()() as session:
        result = ensure_super_admin(session, _settings(bootstrap_super_admin=False))
        user_count = session.query(User).count()

    assert result is None
    assert user_count == 0


def test_bootstrap_logs_when_users_table_is_missing(
    caplog: pytest.LogCaptureFixture,
) -> None:
    from sqlalchemy import create_engine
    from sqlalchemy.orm import Session

    engine = create_engine("sqlite+pysqlite:///:memory:")
    caplog.set_level(logging.ERROR, logger="app.services.bootstrap_service")
    try:
        with Session(engine) as session:
            result = ensure_super_admin(session, _settings())
    finally:
        engine.dispose()

    assert result is None
    assert "users table is missing" in caplog.text


def test_application_startup_runs_bootstrap(monkeypatch: pytest.MonkeyPatch) -> None:
    import app.models
    from app.core.config import get_settings
    from app.database.base import Base
    from app.database.session import get_engine
    from app.main import app

    monkeypatch.setenv("BOOTSTRAP_SUPER_ADMIN", "true")
    monkeypatch.setenv("SUPER_ADMIN_EMAIL", "startup@example.com")
    monkeypatch.setenv("SUPER_ADMIN_USERNAME", "startup-admin")
    monkeypatch.setenv("SUPER_ADMIN_FULL_NAME", "Startup Admin")
    monkeypatch.setenv("SUPER_ADMIN_PASSWORD", "StartupSecret123")
    get_settings.cache_clear()
    Base.metadata.create_all(get_engine())

    with TestClient(app), get_session_factory()() as session:
        user = session.query(User).filter_by(email="startup@example.com").one()

    assert user.role is UserRole.SUPER_ADMIN
    assert user.is_active is True
    assert user.is_verified is True
