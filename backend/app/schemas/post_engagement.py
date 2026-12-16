"""Post engagement response schemas."""

from pydantic import BaseModel


class PostEngagementRead(BaseModel):
    """Public engagement counts and the caller's reaction state."""

    like_count: int
    comment_count: int
    liked_by_me: bool
