"""Authenticated reader bookmarks and followed-author feed."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, Response, status

from app.core.dependencies import CurrentUser, DatabaseSession
from app.schemas.common import ErrorResponse
from app.schemas.reader import BookmarkStatusRead, FollowStatusRead
from app.schemas.search import ArticleCardPage
from app.services import reader_service
from app.services.exceptions import ServiceError

router = APIRouter()

_ERRORS = {
    status.HTTP_401_UNAUTHORIZED: {"model": ErrorResponse},
    status.HTTP_403_FORBIDDEN: {"model": ErrorResponse},
    status.HTTP_404_NOT_FOUND: {"model": ErrorResponse},
    status.HTTP_409_CONFLICT: {"model": ErrorResponse},
}


def _raise_service_error(exc: ServiceError) -> None:
    raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.get(
    "/bookmarks",
    response_model=ArticleCardPage,
    summary="List saved public articles",
    responses=_ERRORS,
)
def list_bookmarks(
    user: CurrentUser,
    session: DatabaseSession,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> ArticleCardPage:
    return reader_service.bookmarks_page(
        session, user, page=page, page_size=page_size
    )


@router.get(
    "/bookmarks/{post_id}/status",
    response_model=BookmarkStatusRead,
    summary="Read bookmark status for a public article",
    responses=_ERRORS,
)
def read_bookmark_status(
    post_id: UUID, user: CurrentUser, session: DatabaseSession
) -> BookmarkStatusRead:
    try:
        bookmarked = reader_service.bookmark_status(session, user, post_id)
    except ServiceError as exc:
        _raise_service_error(exc)
    return BookmarkStatusRead(bookmarked=bookmarked)


@router.post(
    "/bookmarks/{post_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Save a public article",
    responses=_ERRORS,
)
def save_bookmark(
    post_id: UUID, user: CurrentUser, session: DatabaseSession
) -> Response:
    try:
        reader_service.bookmark_post(session, user, post_id)
    except ServiceError as exc:
        _raise_service_error(exc)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.delete(
    "/bookmarks/{post_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Remove a saved article",
    responses=_ERRORS,
)
def delete_bookmark(
    post_id: UUID, user: CurrentUser, session: DatabaseSession
) -> Response:
    reader_service.remove_bookmark(session, user, post_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(
    "/following-feed",
    response_model=ArticleCardPage,
    summary="Read articles from followed authors",
    responses=_ERRORS,
)
def following_feed(
    user: CurrentUser,
    session: DatabaseSession,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> ArticleCardPage:
    return reader_service.following_feed(
        session, user, page=page, page_size=page_size
    )


@router.get(
    "/following/{author_id}",
    response_model=FollowStatusRead,
    summary="Read whether the caller follows an author",
    responses=_ERRORS,
)
def read_follow_status(
    author_id: UUID, user: CurrentUser, session: DatabaseSession
) -> FollowStatusRead:
    try:
        following = reader_service.follow_status(session, user, author_id)
    except ServiceError as exc:
        _raise_service_error(exc)
    return FollowStatusRead(following=following)


@router.put(
    "/following/{author_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Follow an author",
    responses=_ERRORS,
)
def follow_author(
    author_id: UUID, user: CurrentUser, session: DatabaseSession
) -> Response:
    try:
        reader_service.follow_author(session, user, author_id)
    except ServiceError as exc:
        _raise_service_error(exc)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.delete(
    "/following/{author_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Unfollow an author",
    responses=_ERRORS,
)
def unfollow_author(
    author_id: UUID, user: CurrentUser, session: DatabaseSession
) -> Response:
    reader_service.unfollow_author(session, user, author_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
