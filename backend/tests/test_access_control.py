"""Content permission defaults, delegation, and moderation API tests."""

from __future__ import annotations

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.database.session import get_session_factory
from app.models.user import User, UserRole

PASSWORD = "Sup3rSecret12"


def _register(client: TestClient, username: str, email: str) -> None:
    response = client.post(
        "/api/v1/auth/register",
        json={
            "username": username,
            "email": email,
            "password": PASSWORD,
            "password_confirm": PASSWORD,
            "full_name": username,
        },
    )
    assert response.status_code == 201


def _set_role(email: str, role: UserRole) -> None:
    with get_session_factory()() as session:
        user = session.scalar(select(User).where(User.email == email))
        assert user is not None
        user.role = role
        session.commit()


def _token(client: TestClient, email: str) -> str:
    response = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": PASSWORD},
    )
    assert response.status_code == 200
    return str(response.json()["access_token"])


def _headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _create_user(
    client: TestClient, username: str, email: str, role: UserRole
) -> str:
    _register(client, username, email)
    _set_role(email, role)
    return _token(client, email)


def _publish(client: TestClient, token: str) -> dict[str, object]:
    created = client.post(
        "/api/v1/posts",
        headers=_headers(token),
        json={
            "title": "A Permission Test Article",
            "content": "Content for direct moderation permission checks.",
        },
    )
    assert created.status_code == 201, created.text
    published = client.post(
        f"/api/v1/posts/{created.json()['id']}/publish",
        headers=_headers(token),
    )
    assert published.status_code == 200, published.text
    return published.json()


def test_super_admin_can_grant_and_revoke_content_permission(
    client: TestClient,
) -> None:
    super_admin = _create_user(
        client,
        "Root",
        "root.access@example.com",
        UserRole.SUPER_ADMIN,
    )
    reader = _create_user(
        client,
        "Reader",
        "reader.access@example.com",
        UserRole.READER,
    )

    assert client.get(
        "/api/v1/access-control/users",
        headers=_headers(reader),
    ).status_code == 403
    reader_permissions = client.get(
        "/api/v1/access-control/me",
        headers=_headers(reader),
    )
    assert reader_permissions.status_code == 200
    assert "posts.create" not in reader_permissions.json()["permissions"]

    promoted = client.patch(
        f"/api/v1/access-control/users/{_user_id('reader.access@example.com')}/role",
        headers=_headers(super_admin),
        json={"role": "moderator"},
    )
    assert promoted.status_code == 200, promoted.text
    grant = client.patch(
        f"/api/v1/access-control/users/{_user_id('reader.access@example.com')}/permissions",
        headers=_headers(super_admin),
        json={"permission": "posts.create", "allowed": True},
    )
    assert grant.status_code == 200, grant.text
    assert client.post(
        "/api/v1/posts",
        headers=_headers(reader),
        json={"title": "A Granted Publishing Permission", "content": "Draft"},
    ).status_code == 201

    revoke = client.patch(
        f"/api/v1/access-control/users/{_user_id('reader.access@example.com')}/permissions",
        headers=_headers(super_admin),
        json={"permission": "posts.create", "allowed": False},
    )
    assert revoke.status_code == 200, revoke.text
    denied = client.post(
        "/api/v1/posts",
        headers=_headers(reader),
        json={"title": "A Revoked Publishing Permission", "content": "Draft"},
    )
    assert denied.status_code == 403

    audit = client.get("/api/v1/access-control/audit", headers=_headers(super_admin))
    assert audit.status_code == 200
    assert {item["action"] for item in audit.json()["items"]} == {
        "permission_changed",
        "role_changed",
    }


def test_moderator_permissions_are_enforced_by_direct_api_requests(
    client: TestClient,
) -> None:
    author = _create_user(
        client, "Author", "author.moderation@example.com", UserRole.AUTHOR
    )
    moderator = _create_user(
        client, "Moderator", "moderator.moderation@example.com", UserRole.MODERATOR
    )
    reader = _create_user(
        client, "Reader", "reader.moderation@example.com", UserRole.READER
    )
    post = _publish(client, author)
    path = f"/api/v1/moderation/posts/{post['id']}/status"
    comment = client.post(
        f"/api/v1/posts/{post['id']}/comments",
        headers=_headers(reader),
        json={"body": "Please review this comment."},
    )
    assert comment.status_code == 201

    denied = client.patch(
        path,
        headers=_headers(reader),
        json={"action": "hide", "reason": "Not authorized"},
    )
    assert denied.status_code == 403
    moderated_comment = client.patch(
        f"/api/v1/moderation/comments/{comment.json()['id']}/status",
        headers=_headers(moderator),
        json={"status": "hidden", "reason": "Policy review"},
    )
    assert moderated_comment.status_code == 200, moderated_comment.text
    assert moderated_comment.json()["status"] == "hidden"
    deleted_comment = client.delete(
        f"/api/v1/comments/{comment.json()['id']}",
        headers=_headers(moderator),
    )
    assert deleted_comment.status_code == 404

    hidden = client.patch(
        path,
        headers=_headers(moderator),
        json={"action": "hide", "reason": "Policy review"},
    )
    assert hidden.status_code == 200, hidden.text
    assert hidden.json()["status"] == "hidden"


def test_author_comment_moderation_stays_scoped_to_own_posts(
    client: TestClient,
) -> None:
    author = _create_user(
        client, "Writer", "writer.scope@example.com", UserRole.AUTHOR
    )
    another_author = _create_user(
        client, "Other", "other.scope@example.com", UserRole.AUTHOR
    )
    article = _publish(client, another_author)
    global_list = client.get("/api/v1/moderation/comments", headers=_headers(author))
    assert global_list.status_code == 403

    create_comment = client.post(
        f"/api/v1/posts/{article['id']}/comments",
        headers=_headers(author),
        json={"body": "A comment that belongs to a different author's article."},
    )
    assert create_comment.status_code == 201
    review = client.patch(
        f"/api/v1/moderation/comments/{create_comment.json()['id']}/status",
        headers=_headers(author),
        json={"status": "hidden", "reason": "Not my article"},
    )
    assert review.status_code == 403


def _user_id(email: str) -> str:
    with get_session_factory()() as session:
        user = session.scalar(select(User).where(User.email == email))
        assert user is not None
        return str(user.id)
