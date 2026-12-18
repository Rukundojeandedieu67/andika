"""API version 1 route registration."""

from fastapi import APIRouter

from app.api.v1.endpoints import (
    access_control,
    analytics,
    auth,
    author_applications,
    categories,
    chats,
    comments,
    health,
    invitations,
    media,
    moderation,
    notifications,
    posts,
    publications,
    reader,
    search,
    system,
    tags,
    users,
)

api_router = APIRouter()
api_router.include_router(health.router, prefix="/health", tags=["health"])
api_router.include_router(system.router, prefix="/system", tags=["system"])
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(users.router, prefix="/users", tags=["users"])
api_router.include_router(
    access_control.router, prefix="/access-control", tags=["access-control"]
)
api_router.include_router(
    author_applications.router, prefix="/author-applications", tags=["authors"]
)
api_router.include_router(reader.router, prefix="/reader", tags=["reader"])
api_router.include_router(posts.router, prefix="/posts", tags=["posts"])
api_router.include_router(comments.router, tags=["comments"])
api_router.include_router(moderation.router, prefix="/moderation", tags=["moderation"])
api_router.include_router(categories.router, prefix="/categories", tags=["categories"])
api_router.include_router(tags.router, prefix="/tags", tags=["tags"])
api_router.include_router(media.router, prefix="/media", tags=["media"])
api_router.include_router(publications.router, prefix="/publications", tags=["publications"])
api_router.include_router(invitations.router, prefix="/invitations", tags=["publications"])
api_router.include_router(search.router, prefix="/search", tags=["search"])
api_router.include_router(search.discovery_router, prefix="/discovery", tags=["discovery"])
api_router.include_router(notifications.router, prefix="/notifications", tags=["notifications"])
api_router.include_router(analytics.router, prefix="/analytics", tags=["analytics"])
api_router.include_router(chats.router, prefix="/chats", tags=["chats"])
