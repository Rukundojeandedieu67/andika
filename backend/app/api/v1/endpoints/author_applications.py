"""Reader author-access requests and administrator review."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, status

from app.core.dependencies import AdminUser, CurrentUser, DatabaseSession
from app.models.reader import AuthorApplicationStatus
from app.schemas.common import ErrorResponse
from app.schemas.reader import (
    AuthorApplicationCreate,
    AuthorApplicationPage,
    AuthorApplicationRead,
    AuthorApplicationReview,
)
from app.services import reader_service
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
    "/mine",
    response_model=AuthorApplicationRead | None,
    summary="Read my latest author-access request",
    responses=_ERRORS,
)
def read_my_application(
    user: CurrentUser, session: DatabaseSession
) -> AuthorApplicationRead | None:
    application = reader_service.my_author_application(session, user)
    return (
        None
        if application is None
        else AuthorApplicationRead.model_validate(application)
    )


@router.post(
    "",
    response_model=AuthorApplicationRead,
    status_code=status.HTTP_201_CREATED,
    summary="Request author access",
    responses=_ERRORS,
)
def submit_application(
    payload: AuthorApplicationCreate,
    user: CurrentUser,
    session: DatabaseSession,
) -> AuthorApplicationRead:
    try:
        application = reader_service.submit_author_application(
            session, user, payload
        )
    except ServiceError as exc:
        _raise_service_error(exc)
    return AuthorApplicationRead.model_validate(application)


@router.get(
    "",
    response_model=AuthorApplicationPage,
    summary="List author-access requests for review",
    responses=_ERRORS,
)
def list_applications(
    _: AdminUser,
    session: DatabaseSession,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 25,
    application_status: Annotated[
        AuthorApplicationStatus | None, Query(alias="status")
    ] = AuthorApplicationStatus.PENDING,
) -> AuthorApplicationPage:
    items, total = reader_service.list_author_applications(
        session,
        page=page,
        page_size=page_size,
        status_filter=application_status,
    )
    return AuthorApplicationPage(
        items=[AuthorApplicationRead.model_validate(item) for item in items],
        page=page,
        page_size=page_size,
        total=total,
    )


@router.patch(
    "/{application_id}/review",
    response_model=AuthorApplicationRead,
    summary="Approve or reject an author-access request",
    responses=_ERRORS,
)
def review_application(
    application_id: UUID,
    payload: AuthorApplicationReview,
    admin: AdminUser,
    session: DatabaseSession,
) -> AuthorApplicationRead:
    try:
        application = reader_service.review_author_application(
            session,
            application_id=application_id,
            actor=admin,
            payload=payload,
        )
    except ServiceError as exc:
        _raise_service_error(exc)
    return AuthorApplicationRead.model_validate(application)
