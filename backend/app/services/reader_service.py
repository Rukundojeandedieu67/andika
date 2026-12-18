"""Reader bookmarks, author follows, and author-access applications."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.models.access_control import AccessControlAuditLog
from app.models.post import Post
from app.models.reader import (
    AuthorApplication,
    AuthorApplicationStatus,
    AuthorFollow,
    PostBookmark,
)
from app.models.user import User, UserRole
from app.repositories.search_repository import SearchRepository
from app.schemas.reader import AuthorApplicationCreate, AuthorApplicationReview
from app.schemas.search import ArticleCardPage
from app.services import search_service
from app.services.exceptions import ConflictError, NotFoundError
from app.services.permissions import has_permission, require_permission
from app.services.visibility import is_publicly_listed


def bookmarks_page(
    session: Session, user: User, *, page: int, page_size: int
) -> ArticleCardPage:
    require_permission(session, user, "posts.view")
    posts, total = SearchRepository(session).page_bookmarks(
        user.id, page=page, page_size=page_size
    )
    return search_service.article_card_page(
        session, posts, page=page, page_size=page_size, total=total
    )


def following_feed(
    session: Session, user: User, *, page: int, page_size: int
) -> ArticleCardPage:
    require_permission(session, user, "posts.view")
    posts, total = SearchRepository(session).page_following_feed(
        user.id, page=page, page_size=page_size
    )
    return search_service.article_card_page(
        session, posts, page=page, page_size=page_size, total=total
    )


def bookmark_status(session: Session, user: User, post_id: uuid.UUID) -> bool:
    post = _public_post(session, post_id)
    return (
        session.scalar(
            select(PostBookmark.id).where(
                PostBookmark.user_id == user.id,
                PostBookmark.post_id == post.id,
            )
        )
        is not None
    )


def bookmark_post(session: Session, user: User, post_id: uuid.UUID) -> None:
    require_permission(session, user, "posts.view")
    post = _public_post(session, post_id)
    existing = session.scalar(
        select(PostBookmark.id).where(
            PostBookmark.user_id == user.id,
            PostBookmark.post_id == post.id,
        )
    )
    if existing is not None:
        return
    session.add(PostBookmark(user_id=user.id, post_id=post.id))
    try:
        session.flush()
    except IntegrityError as exc:
        session.rollback()
        if session.scalar(
            select(PostBookmark.id).where(
                PostBookmark.user_id == user.id,
                PostBookmark.post_id == post.id,
            )
        ) is None:
            raise ConflictError("The article could not be bookmarked.") from exc


def remove_bookmark(session: Session, user: User, post_id: uuid.UUID) -> None:
    bookmark = session.scalar(
        select(PostBookmark).where(
            PostBookmark.user_id == user.id,
            PostBookmark.post_id == post_id,
        )
    )
    if bookmark is not None:
        session.delete(bookmark)
        session.flush()


def follow_status(
    session: Session, user: User, author_id: uuid.UUID
) -> bool:
    author = _public_author(session, author_id)
    if user.id == author.id:
        return False
    return (
        session.scalar(
            select(AuthorFollow.id).where(
                AuthorFollow.follower_id == user.id,
                AuthorFollow.author_id == author.id,
            )
        )
        is not None
    )


def follow_author(session: Session, user: User, author_id: uuid.UUID) -> None:
    require_permission(session, user, "posts.view")
    author = _public_author(session, author_id)
    if user.id == author.id:
        raise ConflictError("You cannot follow your own author profile.")
    if session.scalar(
        select(AuthorFollow.id).where(
            AuthorFollow.follower_id == user.id,
            AuthorFollow.author_id == author.id,
        )
    ) is not None:
        return
    session.add(AuthorFollow(follower_id=user.id, author_id=author.id))
    try:
        session.flush()
    except IntegrityError as exc:
        session.rollback()
        if session.scalar(
            select(AuthorFollow.id).where(
                AuthorFollow.follower_id == user.id,
                AuthorFollow.author_id == author.id,
            )
        ) is None:
            raise ConflictError("The author could not be followed.") from exc


def unfollow_author(session: Session, user: User, author_id: uuid.UUID) -> None:
    follow = session.scalar(
        select(AuthorFollow).where(
            AuthorFollow.follower_id == user.id,
            AuthorFollow.author_id == author_id,
        )
    )
    if follow is not None:
        session.delete(follow)
        session.flush()


def my_author_application(session: Session, user: User) -> AuthorApplication | None:
    return session.scalar(
        select(AuthorApplication)
        .options(
            joinedload(AuthorApplication.applicant),
            joinedload(AuthorApplication.reviewer),
        )
        .where(AuthorApplication.applicant_id == user.id)
        .order_by(AuthorApplication.created_at.desc(), AuthorApplication.id.desc())
        .limit(1)
    )


def submit_author_application(
    session: Session, user: User, payload: AuthorApplicationCreate
) -> AuthorApplication:
    if user.role is not UserRole.READER or has_permission(
        session, user, "posts.create"
    ):
        raise ConflictError("Your account already has authoring access.")
    if session.scalar(
        select(AuthorApplication.id).where(
            AuthorApplication.applicant_id == user.id,
            AuthorApplication.status.in_(
                (
                    AuthorApplicationStatus.PENDING,
                    AuthorApplicationStatus.APPROVED,
                )
            ),
        )
    ) is not None:
        raise ConflictError("You already have an active author-access request.")

    application = AuthorApplication(
        applicant_id=user.id,
        motivation=payload.motivation.strip(),
        status=AuthorApplicationStatus.PENDING,
    )
    session.add(application)
    try:
        session.flush()
    except IntegrityError as exc:
        session.rollback()
        raise ConflictError("You already have an active author-access request.") from exc
    return _load_application(session, application.id)


def list_author_applications(
    session: Session,
    *,
    page: int,
    page_size: int,
    status_filter: AuthorApplicationStatus | None,
) -> tuple[list[AuthorApplication], int]:
    clauses = (
        []
        if status_filter is None
        else [AuthorApplication.status == status_filter]
    )
    total = session.scalar(
        select(func.count(AuthorApplication.id)).where(*clauses)
    )
    items = session.scalars(
        select(AuthorApplication)
        .options(
            joinedload(AuthorApplication.applicant),
            joinedload(AuthorApplication.reviewer),
        )
        .where(*clauses)
        .order_by(
            AuthorApplication.created_at.desc(), AuthorApplication.id.desc()
        )
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return list(items), int(total or 0)


def review_author_application(
    session: Session,
    *,
    application_id: uuid.UUID,
    actor: User,
    payload: AuthorApplicationReview,
) -> AuthorApplication:
    application = session.scalar(
        select(AuthorApplication)
        .options(
            joinedload(AuthorApplication.applicant),
            joinedload(AuthorApplication.reviewer),
        )
        .where(AuthorApplication.id == application_id)
        .with_for_update(of=AuthorApplication)
    )
    if application is None:
        raise NotFoundError("Author-access request not found.")
    if application.status is not AuthorApplicationStatus.PENDING:
        raise ConflictError("This author-access request has already been reviewed.")

    now = datetime.now(UTC)
    application.status = AuthorApplicationStatus(payload.decision)
    application.review_notes = (
        payload.review_notes.strip() if payload.review_notes else None
    )
    application.reviewed_by = actor.id
    application.reviewer = actor
    application.reviewed_at = now
    application.updated_at = now
    session.add(
        AccessControlAuditLog(
            actor_id=actor.id,
            target_user_id=application.applicant_id,
            action="author_application_reviewed",
            permission=None,
            previous_value=AuthorApplicationStatus.PENDING.value,
            new_value=application.status.value,
        )
    )
    session.flush()
    return _load_application(session, application.id)


def _public_post(session: Session, post_id: uuid.UUID) -> Post:
    post = session.get(Post, post_id)
    if not is_publicly_listed(session, post):
        raise NotFoundError("Published article not found.")
    assert post is not None
    return post


def _public_author(session: Session, author_id: uuid.UUID) -> User:
    author = session.get(User, author_id)
    if (
        author is None
        or not author.is_active
        or not SearchRepository(session).has_public_article(author_id)
    ):
        raise NotFoundError("Public author not found.")
    return author


def _load_application(session: Session, application_id: uuid.UUID) -> AuthorApplication:
    application = session.scalar(
        select(AuthorApplication)
        .options(
            joinedload(AuthorApplication.applicant),
            joinedload(AuthorApplication.reviewer),
        )
        .where(AuthorApplication.id == application_id)
    )
    if application is None:
        raise NotFoundError("Author-access request not found.")
    return application
