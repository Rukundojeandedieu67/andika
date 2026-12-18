"""Transaction-local identity context for PostgreSQL Row Level Security."""

from __future__ import annotations

import json
import uuid

from sqlalchemy import text
from sqlalchemy.orm import Session


def set_rls_identity(
    session: Session,
    user_id: uuid.UUID | None,
    *,
    auth_subject: uuid.UUID | None = None,
    role: str = "authenticated",
) -> None:
    """Set verified auth claims and the mapped ANDIKA user for this transaction."""

    if session.get_bind().dialect.name != "postgresql":
        return
    subject = auth_subject or user_id
    claims: dict[str, str] = {"role": role}
    if subject is not None:
        claims["sub"] = str(subject)
    session.execute(
        text(
            "SELECT "
            "set_config('request.jwt.claim.sub', :subject, true), "
            "set_config('request.jwt.claim.role', :role, true), "
            "set_config('request.jwt.claims', :claims, true), "
            "set_config('andika.user_id', :user_id, true)"
        ),
        {
            "subject": str(subject) if subject is not None else "",
            "role": role,
            "claims": json.dumps(claims),
            "user_id": str(user_id) if user_id is not None else "",
        },
    )
