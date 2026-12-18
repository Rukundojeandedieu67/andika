"""Content permission defaults and audited user-level overrides."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models.access_control import AccessControlAuditLog, UserPermissionOverride
from app.models.reader import AuthorApplication, AuthorApplicationStatus
from app.models.user import User, UserRole
from app.services.exceptions import NotFoundError, ServiceError

PERMISSIONS: dict[str, str] = {
    "posts.view": "View published posts",
    "posts.create": "Create posts",
    "posts.update_own": "Edit own posts",
    "posts.update_any": "Edit any post",
    "posts.delete_own": "Delete own posts",
    "posts.delete_any": "Delete any post",
    "posts.publish": "Publish posts",
    "posts.moderate": "Hide and restore posts",
    "posts.archive": "Archive posts",
    "comments.create": "Create comments",
    "comments.update_own": "Edit own comments",
    "comments.delete_own": "Delete own comments",
    "comments.delete_any": "Delete any comment",
    "comments.moderate": "Moderate comments",
    "comments.report": "Report comments",
    "reactions.create": "Like posts",
    "reports.content_review": "Review content reports",
}

_READER = frozenset(
    {
        "posts.view",
        "comments.create",
        "comments.update_own",
        "comments.delete_own",
        "comments.report",
        "reactions.create",
    }
)
_AUTHOR = _READER | frozenset(
    {
        "posts.create",
        "posts.update_own",
        "posts.delete_own",
        "posts.publish",
        "posts.archive",
        "comments.moderate",
    }
)
_MODERATOR = _READER | frozenset(
    {
        "posts.moderate",
        "comments.moderate",
        "reports.content_review",
    }
)
_ADMIN = frozenset(PERMISSIONS)
_DEFAULTS = {
    UserRole.READER: _READER,
    UserRole.AUTHOR: _AUTHOR,
    UserRole.MODERATOR: _MODERATOR,
    UserRole.ADMIN: _ADMIN,
    UserRole.SUPER_ADMIN: _ADMIN,
}


def has_permission(session: Session, user: User, permission: str) -> bool:
    if permission not in PERMISSIONS:
        raise ValueError(f"Unknown content permission: {permission}")
    if user.role is UserRole.SUPER_ADMIN:
        return True
    override = session.scalar(
        select(UserPermissionOverride.allowed).where(
            UserPermissionOverride.user_id == user.id,
            UserPermissionOverride.permission == permission,
        )
    )
    if override is not None:
        return override
    return permission in _DEFAULTS[user.role]


def require_permission(session: Session, user: User, permission: str) -> None:
    if not has_permission(session, user, permission):
        raise ServiceError("You do not have permission to perform this action.", 403)


def has_platform_permission(session: Session, user: User, permission: str) -> bool:
    if not has_permission(session, user, permission):
        return False
    if user.role is UserRole.AUTHOR and permission == "comments.moderate":
        return session.scalar(
            select(UserPermissionOverride.id).where(
                UserPermissionOverride.user_id == user.id,
                UserPermissionOverride.permission == permission,
                UserPermissionOverride.allowed.is_(True),
            )
        ) is not None
    return True


def permission_details(session: Session, user: User) -> list[dict[str, object]]:
    overrides = {
        item.permission: item.allowed
        for item in session.scalars(
            select(UserPermissionOverride).where(
                UserPermissionOverride.user_id == user.id
            )
        )
    }
    return [
        {
            "key": key,
            "label": label,
            "allowed": overrides.get(key, key in _DEFAULTS[user.role]),
            "overridden": key in overrides,
        }
        for key, label in PERMISSIONS.items()
    ]


def effective_permissions(session: Session, user: User) -> list[str]:
    return [
        str(item["key"])
        for item in permission_details(session, user)
        if item["allowed"]
    ]


def effective_platform_permissions(session: Session, user: User) -> list[str]:
    return [
        str(item["key"])
        for item in permission_details(session, user)
        if item["allowed"]
        and not (
            user.role is UserRole.AUTHOR
            and item["key"] == "comments.moderate"
            and not item["overridden"]
        )
    ]


def get_user(session: Session, user_id: uuid.UUID) -> User | None:
    return session.get(User, user_id)


def list_users(
    session: Session, *, page: int, page_size: int, search: str | None
) -> tuple[list[User], int]:
    clauses = []
    if search:
        term = search.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        pattern = f"%{term}%"
        clauses.append(
            or_(
                User.username.ilike(pattern, escape="\\"),
                User.email.ilike(pattern, escape="\\"),
                User.full_name.ilike(pattern, escape="\\"),
            )
        )
    total = session.scalar(select(func.count(User.id)).where(*clauses))
    rows = session.scalars(
        select(User)
        .where(*clauses)
        .order_by(User.username_key, User.id)
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return list(rows), int(total or 0)


def update_permission(
    session: Session,
    *,
    target_id: uuid.UUID,
    actor: User,
    permission: str,
    allowed: bool,
) -> User:
    if permission not in PERMISSIONS:
        raise ServiceError("Unknown content permission.", 422)
    target = session.get(User, target_id)
    if target is None:
        raise NotFoundError("User not found.")
    if target.role is UserRole.SUPER_ADMIN:
        raise ServiceError("Super administrator permissions cannot be changed.", 403)
    override = session.scalar(
        select(UserPermissionOverride).where(
            UserPermissionOverride.user_id == target.id,
            UserPermissionOverride.permission == permission,
        )
    )
    previous = None if override is None else override.allowed
    if previous is allowed:
        return target
    if override is None:
        override = UserPermissionOverride(
            user_id=target.id,
            permission=permission,
            allowed=allowed,
            updated_by=actor.id,
        )
        session.add(override)
    else:
        override.allowed = allowed
        override.updated_by = actor.id
        override.updated_at = datetime.now(UTC)
    session.add(
        AccessControlAuditLog(
            actor_id=actor.id,
            target_user_id=target.id,
            action="permission_changed",
            permission=permission,
            previous_value=None if previous is None else str(previous).lower(),
            new_value=str(allowed).lower(),
        )
    )
    session.flush()
    return target


def update_role(
    session: Session, *, target_id: uuid.UUID, actor: User, role: UserRole
) -> User:
    target = session.get(User, target_id)
    if target is None:
        raise NotFoundError("User not found.")
    if role is UserRole.SUPER_ADMIN:
        raise ServiceError(
            "Super administrator access can only be configured through bootstrap settings.",
            403,
        )
    if target.role is UserRole.SUPER_ADMIN:
        raise ServiceError("A super administrator role cannot be changed here.", 403)
    if target.id == actor.id:
        raise ServiceError("You cannot change your own role.", 403)
    if target.role is role:
        return target
    previous = target.role
    target.role = role
    target.updated_at = datetime.now(UTC)
    if role is UserRole.AUTHOR:
        approved_application = session.scalar(
            select(AuthorApplication)
            .where(
                AuthorApplication.applicant_id == target.id,
                AuthorApplication.status == AuthorApplicationStatus.APPROVED,
            )
            .with_for_update()
        )
        if approved_application is not None:
            approved_application.status = AuthorApplicationStatus.ACTIVATED
            approved_application.activated_at = datetime.now(UTC)
            approved_application.updated_at = approved_application.activated_at
    session.add(
        AccessControlAuditLog(
            actor_id=actor.id,
            target_user_id=target.id,
            action="role_changed",
            previous_value=previous.value,
            new_value=role.value,
        )
    )
    session.flush()
    return target


def audit_page(
    session: Session, *, page: int, page_size: int
) -> tuple[list[AccessControlAuditLog], int]:
    total = session.scalar(select(func.count(AccessControlAuditLog.id)))
    rows = session.scalars(
        select(AccessControlAuditLog)
        .order_by(
            AccessControlAuditLog.created_at.desc(),
            AccessControlAuditLog.id.desc(),
        )
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return list(rows), int(total or 0)
