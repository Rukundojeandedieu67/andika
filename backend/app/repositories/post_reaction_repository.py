"""Post reaction persistence."""

from __future__ import annotations

import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.post_reaction import PostReaction


class PostReactionRepository:
    """Read and write user likes on posts."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def count_for_post(self, post_id: uuid.UUID) -> int:
        count = self.session.scalar(
            select(func.count(PostReaction.id)).where(PostReaction.post_id == post_id)
        )
        return int(count or 0)

    def find(self, post_id: uuid.UUID, user_id: uuid.UUID) -> PostReaction | None:
        return self.session.scalar(
            select(PostReaction).where(
                PostReaction.post_id == post_id,
                PostReaction.user_id == user_id,
            )
        )

    def add(self, reaction: PostReaction) -> PostReaction:
        self.session.add(reaction)
        self.session.flush()
        return reaction

    def delete(self, reaction: PostReaction) -> None:
        self.session.delete(reaction)
        self.session.flush()
