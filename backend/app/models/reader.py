"""Reader bookmarks and author follows."""

from __future__ import annotations

import enum
import uuid
from datetime import UTC, datetime

from sqlalchemy import (
    CheckConstraint,
    Enum,
    ForeignKey,
    Index,
    Text,
    UniqueConstraint,
    Uuid,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.database.types import UtcDateTime
from app.models.post import Post
from app.models.user import User


class PostBookmark(Base):
    """A reader's saved public article."""

    __tablename__ = "post_bookmarks"
    __table_args__ = (
        UniqueConstraint("user_id", "post_id", name="uq_post_bookmarks_user_post"),
        Index("ix_post_bookmarks_user_created", "user_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    post_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("posts.id", ondelete="CASCADE"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        UtcDateTime, default=lambda: datetime.now(UTC), nullable=False
    )

    user: Mapped[User] = relationship()
    post: Mapped[Post] = relationship()


class AuthorFollow(Base):
    """A reader following an author with public articles."""

    __tablename__ = "author_follows"
    __table_args__ = (
        UniqueConstraint(
            "follower_id", "author_id", name="uq_author_follows_follower_author"
        ),
        CheckConstraint("follower_id <> author_id", name="not_self"),
        Index("ix_author_follows_follower_created", "follower_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    follower_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    author_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        UtcDateTime, default=lambda: datetime.now(UTC), nullable=False
    )

    follower: Mapped[User] = relationship(foreign_keys=[follower_id])
    author: Mapped[User] = relationship(foreign_keys=[author_id])


_ACTIVE_APPLICATION_STATUSES = "status IN ('pending', 'approved')"


class AuthorApplicationStatus(str, enum.Enum):
    """Review and activation states for author access requests."""

    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    ACTIVATED = "activated"


class AuthorApplication(Base):
    """A reader's request to become an author."""

    __tablename__ = "author_applications"
    __table_args__ = (
        CheckConstraint(
            "status IN ('pending', 'approved', 'rejected', 'activated')",
            name="status",
        ),
        Index(
            "uq_author_applications_active_applicant",
            "applicant_id",
            unique=True,
            sqlite_where=text(_ACTIVE_APPLICATION_STATUSES),
            postgresql_where=text(_ACTIVE_APPLICATION_STATUSES),
        ),
        Index("ix_author_applications_status_created", "status", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    applicant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    motivation: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[AuthorApplicationStatus] = mapped_column(
        Enum(
            AuthorApplicationStatus,
            name="author_application_status",
            native_enum=False,
            length=16,
            values_callable=lambda items: [item.value for item in items],
        ),
        default=AuthorApplicationStatus.PENDING,
        nullable=False,
    )
    review_notes: Mapped[str | None] = mapped_column(Text)
    reviewed_by: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(UtcDateTime)
    activated_at: Mapped[datetime | None] = mapped_column(UtcDateTime)
    created_at: Mapped[datetime] = mapped_column(
        UtcDateTime, default=lambda: datetime.now(UTC), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        UtcDateTime,
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
        nullable=False,
    )

    applicant: Mapped[User] = relationship(foreign_keys=[applicant_id])
    reviewer: Mapped[User | None] = relationship(foreign_keys=[reviewed_by])
