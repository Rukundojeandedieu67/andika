"""Super-administrator access-control schemas."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, field_validator

from app.models.user import UserRole


class ManagedUserRead(BaseModel):
    """User identity and role available to the access-control dashboard."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    username: str
    email: str
    full_name: str | None
    role: UserRole
    is_active: bool


class ManagedUserPage(BaseModel):
    items: list[ManagedUserRead]
    page: int
    page_size: int
    total: int


class PermissionItem(BaseModel):
    key: str
    label: str
    allowed: bool
    overridden: bool


class UserPermissionsRead(BaseModel):
    user: ManagedUserRead
    permissions: list[PermissionItem]


class PermissionOverrideUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    permission: str
    allowed: bool


class UserRoleUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role: UserRole

    @field_validator("role")
    @classmethod
    def validate_role(cls, value: UserRole) -> UserRole:
        if value is UserRole.SUPER_ADMIN:
            raise ValueError("Super administrator access cannot be delegated.")
        return value


class AccessControlAuditRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    actor_id: UUID
    target_user_id: UUID
    action: str
    permission: str | None
    previous_value: str | None
    new_value: str
    created_at: datetime


class AccessControlAuditPage(BaseModel):
    items: list[AccessControlAuditRead]
    page: int
    page_size: int
    total: int
