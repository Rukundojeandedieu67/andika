"""Allow media objects to use Supabase Storage."""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "c2f7a9d1e640"
down_revision: str | None = "b3e7a1c94d02"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Permit new media records to identify Supabase as their storage provider."""

    op.drop_constraint("provider", "media", type_="check")
    op.create_check_constraint(
        "provider",
        "media",
        "storage_provider IN ('local', 's3', 'supabase')",
    )


def downgrade() -> None:
    """Restore the prior provider constraint without deleting stored media."""

    connection = op.get_bind()
    has_supabase_media = connection.scalar(
        sa.text(
            "SELECT EXISTS ("
            "SELECT 1 FROM media WHERE storage_provider = 'supabase'"
            ")"
        )
    )
    if has_supabase_media:
        raise RuntimeError(
            "Move Supabase-backed media before downgrading this migration."
        )

    op.drop_constraint("provider", "media", type_="check")
    op.create_check_constraint(
        "provider",
        "media",
        "storage_provider IN ('local', 's3')",
    )
