"""Reader engagement and author-access request schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.reader import AuthorApplicationStatus
from app.schemas.access_control import ManagedUserRead
from app.schemas.post import AuthorPublic


class BookmarkStatusRead(BaseModel):
    bookmarked: bool


class FollowStatusRead(BaseModel):
    following: bool


class AuthorApplicationCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    motivation: str = Field(min_length=50, max_length=2000)

    @field_validator("motivation")
    @classmethod
    def normalize_motivation(cls, value: str) -> str:
        normalized = value.strip()
        if len(normalized) < 50:
            raise ValueError("Please provide at least 50 characters.")
        return normalized


class AuthorApplicationReview(BaseModel):
    model_config = ConfigDict(extra="forbid")

    decision: Literal["approved", "rejected"]
    review_notes: str | None = Field(default=None, max_length=1000)

    @field_validator("review_notes")
    @classmethod
    def normalize_review_notes(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip()
        return normalized or None


class AuthorApplicationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    motivation: str
    status: AuthorApplicationStatus
    review_notes: str | None
    reviewed_at: datetime | None
    activated_at: datetime | None
    created_at: datetime
    updated_at: datetime
    applicant: ManagedUserRead
    reviewer: AuthorPublic | None


class AuthorApplicationPage(BaseModel):
    items: list[AuthorApplicationRead]
    page: int
    page_size: int
    total: int
