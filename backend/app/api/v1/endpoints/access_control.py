"""Super-administrator access-control routes."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, status

from app.core.dependencies import CurrentUser, DatabaseSession, SuperAdminUser
from app.schemas.access_control import (
    AccessControlAuditPage,
    AccessControlAuditRead,
    ManagedUserPage,
    ManagedUserRead,
    PermissionItem,
    PermissionOverrideUpdate,
    UserPermissionsRead,
    UserRoleUpdate,
)
from app.schemas.common import ErrorResponse
from app.services import permissions
from app.services.exceptions import ServiceError

router = APIRouter()

_ERRORS = {
    status.HTTP_401_UNAUTHORIZED: {"model": ErrorResponse},
    status.HTTP_403_FORBIDDEN: {"model": ErrorResponse},
    status.HTTP_404_NOT_FOUND: {"model": ErrorResponse},
    status.HTTP_422_UNPROCESSABLE_CONTENT: {"model": ErrorResponse},
}


def _raise_service_error(exc: ServiceError) -> None:
    raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.get(
    "/me",
    response_model=dict[str, list[str]],
    summary="Read the caller's effective content permissions",
)
def read_my_permissions(
    actor: CurrentUser, session: DatabaseSession
) -> dict[str, list[str]]:
    return {
        "permissions": permissions.effective_permissions(session, actor),
        "platform_permissions": permissions.effective_platform_permissions(
            session, actor
        ),
    }


@router.get(
    "/users",
    response_model=ManagedUserPage,
    summary="List users for access management",
    responses=_ERRORS,
)
def list_users(
    _: SuperAdminUser,
    session: DatabaseSession,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 25,
    search: Annotated[str | None, Query(max_length=200)] = None,
) -> ManagedUserPage:
    """Search users without exposing credentials or account recovery data."""

    items, total = permissions.list_users(
        session, page=page, page_size=page_size, search=search
    )
    return ManagedUserPage(
        items=items,
        page=page,
        page_size=page_size,
        total=total,
    )


@router.get(
    "/users/{user_id}/permissions",
    response_model=UserPermissionsRead,
    summary="Read effective content permissions",
    responses=_ERRORS,
)
def read_user_permissions(
    user_id: UUID,
    _: SuperAdminUser,
    session: DatabaseSession,
) -> UserPermissionsRead:
    user = permissions.get_user(session, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found.")

    return UserPermissionsRead(
        user=ManagedUserRead.model_validate(user),
        permissions=[
            PermissionItem.model_validate(item)
            for item in permissions.permission_details(session, user)
        ],
    )


@router.patch(
    "/users/{user_id}/permissions",
    response_model=UserPermissionsRead,
    summary="Grant or revoke one content permission",
    responses=_ERRORS,
)
def change_user_permission(
    user_id: UUID,
    payload: PermissionOverrideUpdate,
    admin: SuperAdminUser,
    session: DatabaseSession,
) -> UserPermissionsRead:
    try:
        user = permissions.update_permission(
            session,
            target_id=user_id,
            actor=admin,
            permission=payload.permission,
            allowed=payload.allowed,
        )
    except ServiceError as exc:
        _raise_service_error(exc)

    return UserPermissionsRead(
        user=ManagedUserRead.model_validate(user),
        permissions=[
            PermissionItem.model_validate(item)
            for item in permissions.permission_details(session, user)
        ],
    )


@router.patch(
    "/users/{user_id}/role",
    response_model=UserPermissionsRead,
    summary="Assign a non-super-administrator role",
    responses=_ERRORS,
)
def change_user_role(
    user_id: UUID,
    payload: UserRoleUpdate,
    admin: SuperAdminUser,
    session: DatabaseSession,
) -> UserPermissionsRead:
    try:
        user = permissions.update_role(
            session, target_id=user_id, actor=admin, role=payload.role
        )
    except ServiceError as exc:
        _raise_service_error(exc)

    return UserPermissionsRead(
        user=ManagedUserRead.model_validate(user),
        permissions=[
            PermissionItem.model_validate(item)
            for item in permissions.permission_details(session, user)
        ],
    )


@router.get(
    "/audit",
    response_model=AccessControlAuditPage,
    summary="Read access-control audit history",
    responses=_ERRORS,
)
def read_access_control_audit(
    _: SuperAdminUser,
    session: DatabaseSession,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 30,
) -> AccessControlAuditPage:
    entries, total = permissions.audit_page(
        session, page=page, page_size=page_size
    )
    return AccessControlAuditPage(
        items=[AccessControlAuditRead.model_validate(item) for item in entries],
        page=page,
        page_size=page_size,
        total=total,
    )
