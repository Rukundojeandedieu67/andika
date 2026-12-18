"""One-time operations for bootstrapping application accounts."""

from __future__ import annotations

import logging
from datetime import UTC, datetime

from sqlalchemy import inspect
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.security import hash_password
from app.models.user import User, UserRole
from app.repositories.user_repository import UserRepository
from app.services.journal_seed_service import (
    ensure_development_draft_images,
    ensure_journal,
)

logger = logging.getLogger(__name__)


def ensure_super_admin(session: Session, settings: Settings) -> User | None:
    """Create or promote the configured bootstrap account without resetting passwords."""

    if not settings.bootstrap_super_admin:
        return None

    email = settings.super_admin_email
    username = settings.super_admin_username
    password = settings.super_admin_password
    if email is None or username is None or password is None:
        raise ValueError(
            "Super admin bootstrap requires email, username, and password settings."
        )

    if not inspect(session.get_bind()).has_table(User.__tablename__):
        logger.error(
            "Super admin bootstrap skipped: users table is missing; "
            "apply Alembic migrations before starting the application."
        )
        return None

    normalized_email = email.casefold()
    users = UserRepository(session)
    user = users.get_by_email(normalized_email)
    if user is None:
        user = User(
            username=username,
            username_key=username.casefold(),
            email=normalized_email,
            full_name=settings.super_admin_full_name,
            hashed_password=hash_password(password.get_secret_value()),
            role=UserRole.SUPER_ADMIN,
            is_active=True,
            is_verified=True,
        )
        try:
            session.add(user)
            session.flush()
        except IntegrityError:
            session.rollback()
            user = users.get_by_email(normalized_email)
            if user is None:
                raise
            _promote_to_super_admin(user)
            session.flush()
    else:
        _promote_to_super_admin(user)
        session.flush()

    publication = ensure_journal(session, user)
    if settings.environment == "development":
        ensure_development_draft_images(session, publication)
    logger.info("Super admin ensured for %s", normalized_email)
    return user


def _promote_to_super_admin(user: User) -> None:
    """Set the privilege and account-status fields without changing credentials."""

    changed = False
    if user.role is not UserRole.SUPER_ADMIN:
        user.role = UserRole.SUPER_ADMIN
        changed = True
    if not user.is_active:
        user.is_active = True
        changed = True
    if not user.is_verified:
        user.is_verified = True
        changed = True
    if changed:
        user.updated_at = datetime.now(UTC)
