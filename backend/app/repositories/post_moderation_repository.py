"""Post moderation audit persistence."""

from __future__ import annotations

import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.models.post_moderation_log import PostModerationLog


class PostModerationRepository:
    """Read and append immutable post moderation decisions."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def add(self, entry: PostModerationLog) -> PostModerationLog:
        self.session.add(entry)
        self.session.flush()
        return entry

    def last_hide(self, post_id: uuid.UUID) -> PostModerationLog | None:
        return self.session.scalar(
            select(PostModerationLog)
            .where(
                PostModerationLog.post_id == post_id,
                PostModerationLog.action == "hide",
            )
            .order_by(PostModerationLog.created_at.desc(), PostModerationLog.id.desc())
            .limit(1)
        )

    def page(
        self,
        *,
        page: int,
        page_size: int,
        post_id: uuid.UUID | None,
    ) -> tuple[list[PostModerationLog], int]:
        statement = select(PostModerationLog)
        count_statement = select(func.count(PostModerationLog.id))
        if post_id is not None:
            statement = statement.where(PostModerationLog.post_id == post_id)
            count_statement = count_statement.where(PostModerationLog.post_id == post_id)
        total = self.session.scalar(count_statement)
        rows = self.session.scalars(
            statement.options(joinedload(PostModerationLog.moderator))
            .order_by(
                PostModerationLog.created_at.desc(),
                PostModerationLog.id.desc(),
            )
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).all()
        return list(rows), int(total or 0)
