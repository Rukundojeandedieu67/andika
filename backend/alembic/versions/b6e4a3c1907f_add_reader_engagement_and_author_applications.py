"""Add bookmarks, author follows, and author-access applications."""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "b6e4a3c1907f"
down_revision: str | None = "a8f3c1d9e624"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_ACTIVE_APPLICATION_STATUSES = "status IN ('pending', 'approved')"


def upgrade() -> None:
    """Create reader-feature tables and protect user-owned rows with RLS."""

    op.create_table(
        "post_bookmarks",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("post_id", sa.Uuid(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["post_id"], ["posts.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "user_id", "post_id", name="uq_post_bookmarks_user_post"
        ),
    )
    op.create_index(
        "ix_post_bookmarks_user_created",
        "post_bookmarks",
        ["user_id", "created_at"],
    )

    op.create_table(
        "author_follows",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("follower_id", sa.Uuid(), nullable=False),
        sa.Column("author_id", sa.Uuid(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.CheckConstraint("follower_id <> author_id", name="not_self"),
        sa.ForeignKeyConstraint(
            ["author_id"], ["users.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["follower_id"], ["users.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "follower_id",
            "author_id",
            name="uq_author_follows_follower_author",
        ),
    )
    op.create_index(
        "ix_author_follows_follower_created",
        "author_follows",
        ["follower_id", "created_at"],
    )

    op.create_table(
        "author_applications",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("applicant_id", sa.Uuid(), nullable=False),
        sa.Column("motivation", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("review_notes", sa.Text(), nullable=True),
        sa.Column("reviewed_by", sa.Uuid(), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("activated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.CheckConstraint(
            "status IN ('pending', 'approved', 'rejected', 'activated')",
            name="status",
        ),
        sa.ForeignKeyConstraint(
            ["applicant_id"], ["users.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["reviewed_by"], ["users.id"], ondelete="SET NULL"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "uq_author_applications_active_applicant",
        "author_applications",
        ["applicant_id"],
        unique=True,
        postgresql_where=sa.text(_ACTIVE_APPLICATION_STATUSES),
        sqlite_where=sa.text(_ACTIVE_APPLICATION_STATUSES),
    )
    op.create_index(
        "ix_author_applications_status_created",
        "author_applications",
        ["status", "created_at"],
    )

    op.drop_constraint(
        op.f("ck_access_control_audit_logs_action"),
        "access_control_audit_logs",
        type_="check",
    )
    op.create_check_constraint(
        "action",
        "access_control_audit_logs",
        "action IN ('permission_changed', 'role_changed', "
        "'author_application_reviewed')",
    )

    op.execute("ALTER TABLE public.post_bookmarks ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE public.author_follows ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE public.author_applications ENABLE ROW LEVEL SECURITY")

    op.execute(
        """
        CREATE OR REPLACE FUNCTION andika.has_public_author(target_id uuid)
        RETURNS boolean
        LANGUAGE sql
        STABLE
        SECURITY DEFINER
        SET search_path = pg_catalog, public, andika
        AS $$
            SELECT target_id IS NOT NULL AND EXISTS (
                SELECT 1
                FROM public.users AS account
                WHERE account.id = target_id
                  AND account.is_active
                  AND EXISTS (
                      SELECT 1
                      FROM public.posts AS article
                      WHERE article.author_id = account.id
                        AND andika.is_public_post(article.id)
                  )
            )
        $$
        """
    )
    op.execute(
        """
        CREATE OR REPLACE FUNCTION andika.can_request_author_access()
        RETURNS boolean
        LANGUAGE sql
        STABLE
        SECURITY DEFINER
        SET search_path = pg_catalog, public, andika
        AS $$
            SELECT EXISTS (
                SELECT 1
                FROM public.users AS applicant
                WHERE applicant.id = andika.current_user_id()
                  AND applicant.role = 'reader'
                  AND applicant.is_active
            )
        $$
        """
    )

    op.execute(
        """
        CREATE POLICY post_bookmarks_select_owner
        ON public.post_bookmarks FOR SELECT
        USING (user_id = andika.current_user_id())
        """
    )
    op.execute(
        """
        CREATE POLICY post_bookmarks_insert_public_post
        ON public.post_bookmarks FOR INSERT
        WITH CHECK (
            user_id = andika.current_user_id()
            AND andika.is_public_post(post_id)
        )
        """
    )
    op.execute(
        """
        CREATE POLICY post_bookmarks_delete_owner
        ON public.post_bookmarks FOR DELETE
        USING (user_id = andika.current_user_id())
        """
    )

    op.execute(
        """
        CREATE POLICY author_follows_select_owner
        ON public.author_follows FOR SELECT
        USING (follower_id = andika.current_user_id())
        """
    )
    op.execute(
        """
        CREATE POLICY author_follows_insert_owner
        ON public.author_follows FOR INSERT
        WITH CHECK (
            follower_id = andika.current_user_id()
            AND follower_id <> author_id
            AND andika.has_public_author(author_id)
        )
        """
    )
    op.execute(
        """
        CREATE POLICY author_follows_delete_owner
        ON public.author_follows FOR DELETE
        USING (follower_id = andika.current_user_id())
        """
    )

    op.execute(
        """
        CREATE POLICY author_applications_select_owner_or_admin
        ON public.author_applications FOR SELECT
        USING (
            applicant_id = andika.current_user_id()
            OR andika.current_user_is_admin()
        )
        """
    )
    op.execute(
        """
        CREATE POLICY author_applications_insert_pending
        ON public.author_applications FOR INSERT
        WITH CHECK (
            applicant_id = andika.current_user_id()
            AND status = 'pending'
            AND reviewed_by IS NULL
            AND reviewed_at IS NULL
            AND andika.can_request_author_access()
        )
        """
    )
    op.execute(
        """
        CREATE POLICY author_applications_update_admin
        ON public.author_applications FOR UPDATE
        USING (andika.current_user_is_admin())
        WITH CHECK (andika.current_user_is_admin())
        """
    )


def downgrade() -> None:
    """Remove reader-feature policies and tables."""

    for table, policies in (
        (
            "author_applications",
            (
                "author_applications_update_admin",
                "author_applications_insert_pending",
                "author_applications_select_owner_or_admin",
            ),
        ),
        (
            "author_follows",
            (
                "author_follows_delete_owner",
                "author_follows_insert_owner",
                "author_follows_select_owner",
            ),
        ),
        (
            "post_bookmarks",
            (
                "post_bookmarks_delete_owner",
                "post_bookmarks_insert_public_post",
                "post_bookmarks_select_owner",
            ),
        ),
    ):
        for policy in policies:
            op.execute(f"DROP POLICY IF EXISTS {policy} ON public.{table}")
        op.execute(f"ALTER TABLE public.{table} DISABLE ROW LEVEL SECURITY")

    op.drop_index(
        "ix_author_applications_status_created", table_name="author_applications"
    )
    op.drop_index(
        "uq_author_applications_active_applicant", table_name="author_applications"
    )
    op.drop_table("author_applications")
    op.drop_index(
        "ix_author_follows_follower_created", table_name="author_follows"
    )
    op.drop_table("author_follows")
    op.drop_index("ix_post_bookmarks_user_created", table_name="post_bookmarks")
    op.drop_table("post_bookmarks")
    op.execute("DROP FUNCTION IF EXISTS andika.can_request_author_access()")
    op.execute("DROP FUNCTION IF EXISTS andika.has_public_author(uuid)")

    op.drop_constraint(
        op.f("ck_access_control_audit_logs_action"),
        "access_control_audit_logs",
        type_="check",
    )
    op.create_check_constraint(
        "action",
        "access_control_audit_logs",
        "action IN ('permission_changed', 'role_changed')",
    )
