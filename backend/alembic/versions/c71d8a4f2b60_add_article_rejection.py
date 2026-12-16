"""Add an explicit article rejection decision."""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "c71d8a4f2b60"
down_revision: str | None = "ab81f7c042de"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_STATUSES = (
    "'draft', 'submitted', 'in_review', 'changes_requested', 'rejected', "
    "'approved', 'published'"
)
_EVENTS = (
    "comment_received",
    "comment_reply_received",
    "comment_approved",
    "comment_hidden",
    "comment_rejected",
    "publication_invitation_received",
    "publication_invitation_accepted",
    "publication_member_role_changed",
    "publication_member_suspended",
    "publication_member_removed",
    "publication_ownership_transferred",
    "article_submitted_for_review",
    "article_review_started",
    "article_changes_requested",
    "article_rejected",
    "article_approved",
    "article_published",
    "article_unpublished",
)


def upgrade() -> None:
    """Allow and record explicit editorial rejection decisions."""

    op.drop_constraint(op.f("ck_posts_editorial_status"), "posts", type_="check")
    op.create_check_constraint(
        "editorial_status",
        "posts",
        f"editorial_status IS NULL OR editorial_status IN ({_STATUSES})",
    )
    op.drop_constraint(
        op.f("ck_editorial_events_from_status"), "editorial_events", type_="check"
    )
    op.create_check_constraint(
        "from_status",
        "editorial_events",
        f"from_status IS NULL OR from_status IN ({_STATUSES})",
    )
    op.drop_constraint(
        op.f("ck_editorial_events_to_status"), "editorial_events", type_="check"
    )
    op.create_check_constraint(
        "to_status", "editorial_events", f"to_status IN ({_STATUSES})"
    )
    op.drop_constraint(op.f("ck_notifications_type"), "notifications", type_="check")
    op.create_check_constraint(
        "type",
        "notifications",
        "type IN (" + ", ".join(repr(value) for value in _EVENTS) + ")",
    )


def downgrade() -> None:
    """Restore the prior editorial and notification value sets."""

    bind = op.get_bind()
    rejected_posts = bind.scalar(
        sa.text("SELECT count(*) FROM posts WHERE editorial_status = 'rejected'")
    )
    rejected_events = bind.scalar(
        sa.text(
            "SELECT count(*) FROM editorial_events "
            "WHERE from_status = 'rejected' OR to_status = 'rejected'"
        )
    )
    rejected_notifications = bind.scalar(
        sa.text("SELECT count(*) FROM notifications WHERE type = 'article_rejected'")
    )
    if rejected_posts or rejected_events or rejected_notifications:
        raise RuntimeError(
            "Cannot downgrade while article rejection history or notifications exist."
        )

    op.drop_constraint(op.f("ck_notifications_type"), "notifications", type_="check")
    previous_events = [event for event in _EVENTS if event != "article_rejected"]
    op.create_check_constraint(
        "type",
        "notifications",
        "type IN (" + ", ".join(repr(value) for value in previous_events) + ")",
    )
    op.drop_constraint(
        op.f("ck_editorial_events_to_status"), "editorial_events", type_="check"
    )
    previous_statuses = _STATUSES.replace(", 'rejected'", "")
    op.create_check_constraint(
        "to_status", "editorial_events", f"to_status IN ({previous_statuses})"
    )
    op.drop_constraint(
        op.f("ck_editorial_events_from_status"), "editorial_events", type_="check"
    )
    op.create_check_constraint(
        "from_status",
        "editorial_events",
        f"from_status IS NULL OR from_status IN ({previous_statuses})",
    )
    op.drop_constraint(op.f("ck_posts_editorial_status"), "posts", type_="check")
    op.create_check_constraint(
        "editorial_status",
        "posts",
        f"editorial_status IS NULL OR editorial_status IN ({previous_statuses})",
    )
