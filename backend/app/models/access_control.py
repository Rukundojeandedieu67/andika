"""User-level permission overrides and access-control audit history."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    ForeignKey,
    String,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.database.types import UtcDateTime
from app.models.user import User

_CONTENT_PERMISSIONS = (
    "'posts.view', 'posts.create', 'posts.update_own', 'posts.update_any', "
    "'posts.delete_own', 'posts.delete_any', 'posts.publish', 'posts.moderate', "
    "'posts.archive', 'comments.create', 'comments.update_own', "
    "'comments.delete_own', 'comments.delete_any', 'comments.moderate', "
    "'comments.report', 'reactions.create', 'reports.content_review'"
)


class UserPermissionOverride(Base):
    """One explicit permission grant or denial for a user."""

    __tablename__ = "user_permission_overrides"
    __table_args__ = (
        CheckConstraint(
            f"permission IN ({_CONTENT_PERMISSIONS})",
            name="permission",
        ),
        UniqueConstraint(
            "user_id",
            "permission",
            name="uq_user_permission_overrides_user_permission",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    permission: Mapped[str] = mapped_column(String(48), nullable=False)
    allowed: Mapped[bool] = mapped_column(Boolean, nullable=False)
    updated_by: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        UtcDateTime, default=lambda: datetime.now(UTC), nullable=False
    )

    user: Mapped[User] = relationship(foreign_keys=[user_id])
    updater: Mapped[User] = relationship(foreign_keys=[updated_by])


class AccessControlAuditLog(Base):
    """Immutable record of permission and role changes."""

    __tablename__ = "access_control_audit_logs"
    __table_args__ = (
        CheckConstraint(
            "action IN ('permission_changed', 'role_changed', "
            "'author_application_reviewed')",
            name="action",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    actor_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    target_user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    action: Mapped[str] = mapped_column(String(32), nullable=False)
    permission: Mapped[str | None] = mapped_column(String(48))
    previous_value: Mapped[str | None] = mapped_column(String(64))
    new_value: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        UtcDateTime, default=lambda: datetime.now(UTC), nullable=False, index=True
    )

    actor: Mapped[User] = relationship(foreign_keys=[actor_id])
    target_user: Mapped[User] = relationship(foreign_keys=[target_user_id])
