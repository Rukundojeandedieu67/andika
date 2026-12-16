"""Administrator moderation routes."""

from datetime import datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, status

from app.core.dependencies import CurrentUser, DatabaseSession
from app.models.comment import CommentStatus
from app.models.comment_report import ReportStatus
from app.repositories.comment_report_repository import CommentReportRepository
from app.repositories.comment_repository import CommentRepository
from app.repositories.moderation_repository import ModerationRepository
from app.repositories.post_moderation_repository import PostModerationRepository
from app.repositories.post_report_repository import PostReportRepository
from app.schemas.common import ErrorResponse
from app.schemas.moderation import (
    ModerationComment,
    ModerationCommentPage,
    ModerationLogPage,
    ModerationLogRead,
    ModerationStatusUpdate,
    PostModerationLogPage,
    PostModerationLogRead,
    PostModerationUpdate,
    PostReportPage,
    PostReportRead,
    PostReportUpdate,
    ReportPage,
    ReportRead,
    ReportUpdate,
)
from app.schemas.post import PostRead
from app.services import moderation_service, post_engagement_service
from app.services.exceptions import ServiceError

router = APIRouter()

_ERRORS = {
    status.HTTP_401_UNAUTHORIZED: {"model": ErrorResponse},
    status.HTTP_403_FORBIDDEN: {"model": ErrorResponse},
    status.HTTP_404_NOT_FOUND: {"model": ErrorResponse},
    status.HTTP_409_CONFLICT: {"model": ErrorResponse},
    status.HTTP_422_UNPROCESSABLE_CONTENT: {"model": ErrorResponse},
}


def _raise_service_error(exc: ServiceError) -> None:
    raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.get(
    "/comments",
    response_model=ModerationCommentPage,
    summary="List comments for moderation",
    responses=_ERRORS,
)
def list_comments(
    actor: CurrentUser,
    session: DatabaseSession,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    comment_status: Annotated[CommentStatus | None, Query(alias="status")] = None,
    post_id: UUID | None = None,
    author_id: UUID | None = None,
    search: Annotated[str | None, Query(max_length=200)] = None,
    created_from: datetime | None = None,
    created_to: datetime | None = None,
) -> ModerationCommentPage:
    """Return comments across the platform, including ones that are not public."""

    try:
        moderation_service.require_platform_reviewer(
            session, actor, "comments.moderate"
        )
    except ServiceError as exc:
        _raise_service_error(exc)
    items, total = CommentRepository(session).page_for_moderation(
        page=page,
        page_size=page_size,
        post_id=post_id,
        author_id=author_id,
        status=comment_status,
        search=search,
        created_from=created_from,
        created_to=created_to,
    )
    return ModerationCommentPage(
        items=[ModerationComment.model_validate(item) for item in items],
        page=page,
        page_size=page_size,
        total=total,
    )


@router.patch(
    "/comments/{comment_id}/status",
    response_model=ModerationComment,
    summary="Change a comment's moderation status",
    responses=_ERRORS,
)
def set_comment_status(
    comment_id: UUID,
    payload: ModerationStatusUpdate,
    admin: CurrentUser,
    session: DatabaseSession,
) -> ModerationComment:
    """Approve, hide, reject, or restore a comment. The decision is written to the audit log."""

    try:
        comment = moderation_service.moderate_for_admin(
            session,
            comment_id=comment_id,
            actor=admin,
            status=payload.status,
            reason=payload.reason,
        )
    except ServiceError as exc:
        _raise_service_error(exc)
    return ModerationComment.model_validate(comment)


@router.get(
    "/reports",
    response_model=ReportPage,
    summary="List comment reports",
    responses=_ERRORS,
)
def list_reports(
    actor: CurrentUser,
    session: DatabaseSession,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    report_status: Annotated[ReportStatus | None, Query(alias="status")] = None,
    post_id: UUID | None = None,
    created_from: datetime | None = None,
    created_to: datetime | None = None,
) -> ReportPage:
    """Return reports. Reporter email addresses are not included."""

    try:
        moderation_service.require_platform_reviewer(
            session, actor, "reports.content_review"
        )
    except ServiceError as exc:
        _raise_service_error(exc)
    items, total = CommentReportRepository(session).page(
        page=page,
        page_size=page_size,
        status=report_status,
        post_id=post_id,
        created_from=created_from,
        created_to=created_to,
    )
    return ReportPage(
        items=[ReportRead.model_validate(item) for item in items],
        page=page,
        page_size=page_size,
        total=total,
    )


@router.get(
    "/post-reports",
    response_model=PostReportPage,
    summary="List reports against posts",
    responses=_ERRORS,
)
def list_post_reports(
    actor: CurrentUser,
    session: DatabaseSession,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    report_status: Annotated[ReportStatus | None, Query(alias="status")] = None,
    post_id: UUID | None = None,
    created_from: datetime | None = None,
    created_to: datetime | None = None,
) -> PostReportPage:
    """Return paginated post reports with post context for triage."""

    try:
        moderation_service.require_platform_reviewer(
            session, actor, "reports.content_review"
        )
    except ServiceError as exc:
        _raise_service_error(exc)
    items, total = PostReportRepository(session).page(
        page=page,
        page_size=page_size,
        status=report_status,
        post_id=post_id,
        created_from=created_from,
        created_to=created_to,
    )
    return PostReportPage(
        items=[PostReportRead.model_validate(item) for item in items],
        page=page,
        page_size=page_size,
        total=total,
    )


@router.patch(
    "/post-reports/{report_id}",
    response_model=PostReportRead,
    summary="Review a post report",
    responses=_ERRORS,
)
def review_post_report(
    report_id: UUID,
    payload: PostReportUpdate,
    admin: CurrentUser,
    session: DatabaseSession,
) -> PostReportRead:
    """Record a moderator decision; reviewing a report does not alter its post."""

    try:
        report = post_engagement_service.review_post_report(
            session,
            report_id=report_id,
            actor=admin,
            status=payload.status,
            resolution_details=payload.resolution_details,
        )
    except ServiceError as exc:
        _raise_service_error(exc)
    return PostReportRead.model_validate(report)


@router.patch(
    "/posts/{post_id}/status",
    response_model=PostRead,
    summary="Hide or restore a post",
    responses=_ERRORS,
)
def moderate_post(
    post_id: UUID,
    payload: PostModerationUpdate,
    admin: CurrentUser,
    session: DatabaseSession,
) -> PostRead:
    """Hide or restore a public post and record the administrator decision."""

    try:
        post = post_engagement_service.moderate_post(
            session,
            post_id=post_id,
            actor=admin,
            action=payload.action,
            reason=payload.reason,
        )
    except ServiceError as exc:
        _raise_service_error(exc)
    return PostRead.model_validate(post)


@router.get(
    "/post-logs",
    response_model=PostModerationLogPage,
    summary="List post moderation history",
    responses=_ERRORS,
)
def list_post_moderation_logs(
    actor: CurrentUser,
    session: DatabaseSession,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    post_id: UUID | None = None,
) -> PostModerationLogPage:
    """Return immutable post hide and restore decisions."""

    try:
        moderation_service.require_platform_reviewer(
            session, actor, "posts.moderate"
        )
    except ServiceError as exc:
        _raise_service_error(exc)
    items, total = PostModerationRepository(session).page(
        page=page,
        page_size=page_size,
        post_id=post_id,
    )
    return PostModerationLogPage(
        items=[PostModerationLogRead.model_validate(item) for item in items],
        page=page,
        page_size=page_size,
        total=total,
    )


@router.patch(
    "/reports/{report_id}",
    response_model=ReportRead,
    summary="Review a comment report",
    responses=_ERRORS,
)
def review_report(
    report_id: UUID,
    payload: ReportUpdate,
    admin: CurrentUser,
    session: DatabaseSession,
) -> ReportRead:
    """Resolve or dismiss a report. The comment is not deleted."""

    try:
        report = moderation_service.review_report(
            session,
            report_id=report_id,
            actor=admin,
            status=payload.status,
        )
    except ServiceError as exc:
        _raise_service_error(exc)
    return ReportRead.model_validate(report)


@router.get(
    "/logs",
    response_model=ModerationLogPage,
    summary="List moderation history",
    responses=_ERRORS,
)
def list_logs(
    actor: CurrentUser,
    session: DatabaseSession,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    comment_id: UUID | None = None,
    moderator_id: UUID | None = None,
    created_from: datetime | None = None,
    created_to: datetime | None = None,
) -> ModerationLogPage:
    """Return moderation decisions. These records are not editable."""

    try:
        moderation_service.require_platform_reviewer(
            session, actor, "comments.moderate"
        )
    except ServiceError as exc:
        _raise_service_error(exc)
    items, total = ModerationRepository(session).page(
        page=page,
        page_size=page_size,
        comment_id=comment_id,
        moderator_id=moderator_id,
        created_from=created_from,
        created_to=created_to,
    )
    return ModerationLogPage(
        items=[ModerationLogRead.model_validate(item) for item in items],
        page=page,
        page_size=page_size,
        total=total,
    )
