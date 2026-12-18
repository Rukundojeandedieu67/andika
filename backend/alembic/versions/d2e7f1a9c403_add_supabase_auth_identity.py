"""Add a Supabase Auth identity mapping for existing ANDIKA profiles."""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "d2e7f1a9c403"
down_revision: str | None = "c71d8a4f2b60"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("supabase_auth_id", sa.Uuid(), nullable=True),
    )
    op.create_index(
        "ix_users_supabase_auth_id",
        "users",
        ["supabase_auth_id"],
        unique=True,
    )


def downgrade() -> None:
    op.drop_index("ix_users_supabase_auth_id", table_name="users")
    op.drop_column("users", "supabase_auth_id")
