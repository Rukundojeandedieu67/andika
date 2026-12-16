"""Add post reactions and reports."""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "f2b6c8d1a903"
down_revision: str | None = "c2f7a9d1e640"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Create engagement, post-report, and post-moderation tables."""

    op.drop_constraint("status", "posts", type_="check")
    op.create_check_constraint(
        "status",
        "posts",
        "status IN ('draft', 'published', 'archived', 'hidden')",
    )

    op.create_table(
        "post_reactions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("post_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["post_id"],
            ["posts.id"],
            name="fk_post_reactions_post_id_posts",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_post_reactions_user_id_users",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_post_reactions"),
        sa.UniqueConstraint(
            "post_id", "user_id", name="uq_post_reactions_post_user"
        ),
    )
    op.create_index("ix_post_reactions_post_id", "post_reactions", ["post_id"])
    op.create_index("ix_post_reactions_user_id", "post_reactions", ["user_id"])

    op.create_table(
        "post_reports",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("post_id", sa.Uuid(), nullable=False),
        sa.Column("reporter_id", sa.Uuid(), nullable=False),
        sa.Column("reason", sa.String(length=32), nullable=False),
        sa.Column("description", sa.String(length=500), nullable=True),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("reviewed_by", sa.Uuid(), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("resolution_details", sa.String(length=500), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.CheckConstraint(
            "reason IN ('spam', 'harassment', 'hate_speech', 'misinformation', "
            "'inappropriate_content', 'other')",
            name="reason",
        ),
        sa.CheckConstraint(
            "status IN ('open', 'resolved', 'dismissed')",
            name="status",
        ),
        sa.ForeignKeyConstraint(
            ["post_id"],
            ["posts.id"],
            name="fk_post_reports_post_id_posts",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["reporter_id"],
            ["users.id"],
            name="fk_post_reports_reporter_id_users",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["reviewed_by"],
            ["users.id"],
            name="fk_post_reports_reviewed_by_users",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_post_reports"),
        sa.UniqueConstraint(
            "post_id",
            "reporter_id",
            name="uq_post_reports_post_id_reporter_id",
        ),
    )
    op.create_index("ix_post_reports_post_id", "post_reports", ["post_id"])
    op.create_index("ix_post_reports_reporter_id", "post_reports", ["reporter_id"])
    op.create_index("ix_post_reports_status", "post_reports", ["status"])
    op.create_index("ix_post_reports_reviewed_by", "post_reports", ["reviewed_by"])
    op.create_index("ix_post_reports_created_at", "post_reports", ["created_at"])

    op.create_table(
        "post_moderation_logs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("post_id", sa.Uuid(), nullable=False),
        sa.Column("moderator_id", sa.Uuid(), nullable=False),
        sa.Column("action", sa.String(length=16), nullable=False),
        sa.Column("previous_status", sa.String(length=32), nullable=False),
        sa.Column("new_status", sa.String(length=32), nullable=False),
        sa.Column("reason", sa.String(length=500), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.CheckConstraint("action IN ('hide', 'restore')", name="action"),
        sa.CheckConstraint(
            "previous_status IN ('draft', 'published', 'archived', 'hidden')",
            name="previous_status",
        ),
        sa.CheckConstraint(
            "new_status IN ('draft', 'published', 'archived', 'hidden')",
            name="new_status",
        ),
        sa.ForeignKeyConstraint(
            ["post_id"],
            ["posts.id"],
            name="fk_post_moderation_logs_post_id_posts",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["moderator_id"],
            ["users.id"],
            name="fk_post_moderation_logs_moderator_id_users",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_post_moderation_logs"),
    )
    op.create_index(
        "ix_post_moderation_logs_post_id", "post_moderation_logs", ["post_id"]
    )
    op.create_index(
        "ix_post_moderation_logs_moderator_id",
        "post_moderation_logs",
        ["moderator_id"],
    )
    op.create_index(
        "ix_post_moderation_logs_created_at",
        "post_moderation_logs",
        ["created_at"],
    )


def downgrade() -> None:
    """Remove post engagement data."""

    op.drop_index("ix_post_moderation_logs_created_at", table_name="post_moderation_logs")
    op.drop_index(
        "ix_post_moderation_logs_moderator_id", table_name="post_moderation_logs"
    )
    op.drop_index("ix_post_moderation_logs_post_id", table_name="post_moderation_logs")
    op.drop_table("post_moderation_logs")
    op.drop_index("ix_post_reports_created_at", table_name="post_reports")
    op.drop_index("ix_post_reports_reviewed_by", table_name="post_reports")
    op.drop_index("ix_post_reports_status", table_name="post_reports")
    op.drop_index("ix_post_reports_reporter_id", table_name="post_reports")
    op.drop_index("ix_post_reports_post_id", table_name="post_reports")
    op.drop_table("post_reports")
    op.drop_index("ix_post_reactions_user_id", table_name="post_reactions")
    op.drop_index("ix_post_reactions_post_id", table_name="post_reactions")
    op.drop_table("post_reactions")
    op.drop_constraint("status", "posts", type_="check")
    op.create_check_constraint(
        "status",
        "posts",
        "status IN ('draft', 'published', 'archived')",
    )
