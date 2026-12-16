"""Audit history for administrator post moderation."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import CheckConstraint, ForeignKey, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.database.types import UtcDateTime
from app.models.post import Post
from app.models.user import User


class PostModerationLog(Base):
    """An immutable hide or restore decision for a post."""

    __tablename__ = "post_moderation_logs"
    __table_args__ = (
        CheckConstraint("action IN ('hide', 'restore')", name="action"),
        CheckConstraint(
            "previous_status IN ('draft', 'published', 'archived', 'hidden')",
            name="previous_status",
        ),
        CheckConstraint(
            "new_status IN ('draft', 'published', 'archived', 'hidden')",
            name="new_status",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    post_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("posts.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    moderator_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    action: Mapped[str] = mapped_column(String(16), nullable=False)
    previous_status: Mapped[str] = mapped_column(String(32), nullable=False)
    new_status: Mapped[str] = mapped_column(String(32), nullable=False)
    reason: Mapped[str | None] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(
        UtcDateTime, default=lambda: datetime.now(UTC), nullable=False, index=True
    )

    post: Mapped[Post] = relationship()
    moderator: Mapped[User] = relationship()
