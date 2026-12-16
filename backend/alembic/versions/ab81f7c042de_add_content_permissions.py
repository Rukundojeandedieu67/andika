"""Add user-level content permissions and access-control audit logs."""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "ab81f7c042de"
down_revision: str | None = "f2b6c8d1a903"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_PERMISSIONS = (
    "'posts.view', 'posts.create', 'posts.update_own', 'posts.update_any', "
    "'posts.delete_own', 'posts.delete_any', 'posts.publish', 'posts.moderate', "
    "'posts.archive', 'comments.create', 'comments.update_own', "
    "'comments.delete_own', 'comments.delete_any', 'comments.moderate', "
    "'comments.report', 'reactions.create', 'reports.content_review'"
)


def upgrade() -> None:
    """Add moderator and super-administrator roles and permission overrides."""

    op.drop_constraint(op.f("ck_users_role"), "users", type_="check")
    op.create_check_constraint(
        "role",
        "users",
        "role IN ('reader', 'author', 'moderator', 'administrator', "
        "'super_administrator')",
    )

    op.create_table(
        "user_permission_overrides",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("permission", sa.String(length=48), nullable=False),
        sa.Column("allowed", sa.Boolean(), nullable=False),
        sa.Column("updated_by", sa.Uuid(), nullable=False),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.CheckConstraint(f"permission IN ({_PERMISSIONS})", name="permission"),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_user_permission_overrides_user_id_users",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["updated_by"],
            ["users.id"],
            name="fk_user_permission_overrides_updated_by_users",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_user_permission_overrides"),
        sa.UniqueConstraint(
            "user_id",
            "permission",
            name="uq_user_permission_overrides_user_permission",
        ),
    )
    op.create_index(
        "ix_user_permission_overrides_user_id",
        "user_permission_overrides",
        ["user_id"],
    )

    op.create_table(
        "access_control_audit_logs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("actor_id", sa.Uuid(), nullable=False),
        sa.Column("target_user_id", sa.Uuid(), nullable=False),
        sa.Column("action", sa.String(length=32), nullable=False),
        sa.Column("permission", sa.String(length=48), nullable=True),
        sa.Column("previous_value", sa.String(length=64), nullable=True),
        sa.Column("new_value", sa.String(length=64), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.CheckConstraint(
            "action IN ('permission_changed', 'role_changed')",
            name="action",
        ),
        sa.ForeignKeyConstraint(
            ["actor_id"],
            ["users.id"],
            name="fk_access_control_audit_logs_actor_id_users",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["target_user_id"],
            ["users.id"],
            name="fk_access_control_audit_logs_target_user_id_users",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_access_control_audit_logs"),
    )
    op.create_index(
        "ix_access_control_audit_logs_actor_id",
        "access_control_audit_logs",
        ["actor_id"],
    )
    op.create_index(
        "ix_access_control_audit_logs_target_user_id",
        "access_control_audit_logs",
        ["target_user_id"],
    )
    op.create_index(
        "ix_access_control_audit_logs_created_at",
        "access_control_audit_logs",
        ["created_at"],
    )


def downgrade() -> None:
    """Remove access-control overrides and restore the old role constraint."""

    op.drop_index(
        "ix_access_control_audit_logs_created_at",
        table_name="access_control_audit_logs",
    )
    op.drop_index(
        "ix_access_control_audit_logs_target_user_id",
        table_name="access_control_audit_logs",
    )
    op.drop_index(
        "ix_access_control_audit_logs_actor_id",
        table_name="access_control_audit_logs",
    )
    op.drop_table("access_control_audit_logs")
    op.drop_index(
        "ix_user_permission_overrides_user_id",
        table_name="user_permission_overrides",
    )
    op.drop_table("user_permission_overrides")
    op.drop_constraint(op.f("ck_users_role"), "users", type_="check")
    op.create_check_constraint(
        "role",
        "users",
        "role IN ('reader', 'author', 'administrator')",
    )
