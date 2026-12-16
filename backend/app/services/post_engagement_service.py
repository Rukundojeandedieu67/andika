"""Post reactions and reports."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.comment import Comment, CommentStatus
from app.models.comment_report import ReportReason, ReportStatus
from app.models.post import Post, PostStatus
from app.models.post_moderation_log import PostModerationLog
from app.models.post_reaction import PostReaction
from app.models.post_report import PostReport
from app.models.user import User
from app.repositories.post_moderation_repository import PostModerationRepository
from app.repositories.post_reaction_repository import PostReactionRepository
from app.repositories.post_report_repository import PostReportRepository
from app.repositories.post_repository import PostRepository
from app.services.exceptions import ConflictError, NotFoundError
from app.services.permissions import require_permission
from app.services.visibility import is_publicly_listed


def engagement(
    session: Session, post_id: uuid.UUID, viewer: User | None
) -> tuple[int, int, bool]:
    post = _public_post(session, post_id)
    reactions = PostReactionRepository(session)
    comment_count = session.scalar(
        select(func.count(Comment.id)).where(
            Comment.post_id == post.id,
            Comment.status == CommentStatus.APPROVED,
            Comment.deleted_at.is_(None),
        )
    )
    return (
        reactions.count_for_post(post.id),
        int(comment_count or 0),
        viewer is not None and reactions.find(post.id, viewer.id) is not None,
    )


def like_post(session: Session, post_id: uuid.UUID, actor: User) -> None:
    require_permission(session, actor, "reactions.create")
    post = _public_post(session, post_id)
    reactions = PostReactionRepository(session)
    if reactions.find(post.id, actor.id) is not None:
        raise ConflictError("You have already liked this post.")
    try:
        reactions.add(PostReaction(post_id=post.id, user_id=actor.id))
    except IntegrityError as exc:
        session.rollback()
        raise ConflictError("You have already liked this post.") from exc


def unlike_post(session: Session, post_id: uuid.UUID, actor: User) -> None:
    require_permission(session, actor, "reactions.create")
    post = _public_post(session, post_id)
    reactions = PostReactionRepository(session)
    reaction = reactions.find(post.id, actor.id)
    if reaction is not None:
        reactions.delete(reaction)


def create_post_report(
    session: Session,
    *,
    post_id: uuid.UUID,
    reporter: User,
    reason: ReportReason,
    description: str | None,
) -> PostReport:
    require_permission(session, reporter, "comments.report")
    post = _public_post(session, post_id)
    reports = PostReportRepository(session)
    if reports.find_existing(post.id, reporter.id) is not None:
        raise ConflictError("You have already reported that post.")
    report = PostReport(
        post_id=post.id,
        reporter_id=reporter.id,
        reason=reason,
        description=description,
        status=ReportStatus.OPEN,
        reporter=reporter,
    )
    try:
        return reports.add(report)
    except IntegrityError as exc:
        session.rollback()
        raise ConflictError("You have already reported that post.") from exc


def review_post_report(
    session: Session,
    *,
    report_id: uuid.UUID,
    actor: User,
    status: ReportStatus,
    resolution_details: str | None,
) -> PostReport:
    require_permission(session, actor, "reports.content_review")
    report = PostReportRepository(session).get(report_id)
    if report is None:
        raise NotFoundError("Report not found.")
    if report.status is not ReportStatus.OPEN:
        raise ConflictError("That report has already been reviewed.")
    report.status = status
    report.reviewed_by = actor.id
    report.reviewed_at = datetime.now(UTC)
    report.resolution_details = resolution_details
    session.flush()
    return report


def moderate_post(
    session: Session,
    *,
    post_id: uuid.UUID,
    actor: User,
    action: str,
    reason: str | None,
) -> Post:
    require_permission(session, actor, "posts.moderate")
    post = PostRepository(session).get(post_id, lock=True)
    if post is None or post.deleted_at is not None:
        raise NotFoundError()
    previous_status = post.status
    if action == "hide":
        if post.status is not PostStatus.PUBLISHED:
            raise ConflictError("Only a published post can be hidden.")
        post.status = PostStatus.HIDDEN
    elif action == "restore":
        if post.status is not PostStatus.HIDDEN:
            raise ConflictError("Only a hidden post can be restored.")
        previous_hide = PostModerationRepository(session).last_hide(post.id)
        if previous_hide is None:
            raise ConflictError("This post has no moderation history to restore.")
        post.status = PostStatus(previous_hide.previous_status)
    else:
        raise ConflictError("Choose hide or restore.")
    post.updated_at = datetime.now(UTC)
    PostModerationRepository(session).add(
        PostModerationLog(
            post_id=post.id,
            moderator_id=actor.id,
            action=action,
            previous_status=previous_status.value,
            new_status=post.status.value,
            reason=reason,
        )
    )
    session.flush()
    return post


def _public_post(session: Session, post_id: uuid.UUID) -> Post:
    post = PostRepository(session).get(post_id)
    if not is_publicly_listed(session, post):
        raise NotFoundError()
    return post
