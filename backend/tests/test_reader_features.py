"""Reader bookmarks, author follows, and author-access request tests."""

from __future__ import annotations

from uuid import UUID

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.database.session import get_session_factory
from app.models.reader import AuthorApplication, AuthorApplicationStatus
from app.models.user import User, UserRole

PASSWORD = "ReaderFeaturePass12"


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
    assert response.status_code == 201, response.text


def _promote(email: str, role: UserRole) -> None:
    with get_session_factory()() as session:
        user = session.scalar(select(User).where(User.email == email))
        assert user is not None
        user.role = role
        user.is_verified = True
        session.commit()


def _login(client: TestClient, email: str) -> str:
    response = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": PASSWORD},
    )
    assert response.status_code == 200, response.text
    return str(response.json()["access_token"])


def _account(
    client: TestClient, username: str, email: str, role: UserRole = UserRole.READER
) -> str:
    _register(client, username, email)
    _promote(email, role)
    return _login(client, email)


def _headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _publish(client: TestClient, token: str, title: str) -> dict[str, object]:
    created = client.post(
        "/api/v1/posts",
        headers=_headers(token),
        json={"title": title, "content": f"Published writing about {title}."},
    )
    assert created.status_code == 201, created.text
    published = client.post(
        f"/api/v1/posts/{created.json()['id']}/publish",
        headers=_headers(token),
    )
    assert published.status_code == 200, published.text
    return published.json()


def test_bookmarks_are_private_and_following_feed_is_public_only(
    client: TestClient,
) -> None:
    reader = _account(client, "ReaderOne", "reader.one@example.com")
    other_reader = _account(client, "ReaderTwo", "reader.two@example.com")
    author_a = _account(client, "AuthorOne", "author.one@example.com", UserRole.AUTHOR)
    author_b = _account(client, "AuthorTwo", "author.two@example.com", UserRole.AUTHOR)
    post_a = _publish(client, author_a, "A story from the followed author")
    post_b = _publish(client, author_b, "A story from an unfollowed author")
    draft_b = client.post(
        "/api/v1/posts",
        headers=_headers(author_b),
        json={"title": "A private followed-author draft", "content": "Not public."},
    )
    assert draft_b.status_code == 201
    draft = client.post(
        "/api/v1/posts",
        headers=_headers(author_a),
        json={"title": "A private reader feature draft", "content": "Not public."},
    )
    assert draft.status_code == 201

    post_a_id = str(post_a["id"])
    post_b_author_id = str(post_b["author"]["id"])
    draft_id = str(draft.json()["id"])
    assert client.post(
        f"/api/v1/reader/bookmarks/{post_a_id}", headers=_headers(reader)
    ).status_code == 204
    assert client.post(
        f"/api/v1/reader/bookmarks/{post_a_id}", headers=_headers(reader)
    ).status_code == 204
    assert client.post(
        f"/api/v1/reader/bookmarks/{draft_id}", headers=_headers(reader)
    ).status_code == 404

    saved = client.get("/api/v1/reader/bookmarks", headers=_headers(reader))
    assert saved.status_code == 200
    assert [item["id"] for item in saved.json()["items"]] == [post_a_id]
    assert client.get(
        "/api/v1/reader/bookmarks", headers=_headers(other_reader)
    ).json()["items"] == []

    assert client.put(
        f"/api/v1/reader/following/{post_b_author_id}",
        headers=_headers(reader),
    ).status_code == 204
    assert client.put(
        f"/api/v1/reader/following/{post_b_author_id}",
        headers=_headers(reader),
    ).status_code == 204
    feed = client.get("/api/v1/reader/following-feed", headers=_headers(reader))
    assert feed.status_code == 200
    assert [item["id"] for item in feed.json()["items"]] == [str(post_b["id"])]

    assert client.delete(
        f"/api/v1/reader/following/{post_b_author_id}",
        headers=_headers(reader),
    ).status_code == 204
    assert client.get(
        "/api/v1/reader/following-feed", headers=_headers(reader)
    ).json()["items"] == []

    assert client.delete(
        f"/api/v1/reader/bookmarks/{post_a_id}", headers=_headers(reader)
    ).status_code == 204
    assert client.get(
        f"/api/v1/reader/bookmarks/{post_a_id}/status", headers=_headers(reader)
    ).json() == {"bookmarked": False}


def test_following_requires_a_public_author_and_rejects_self_follow(
    client: TestClient,
) -> None:
    author = _account(
        client, "Writer", "writer.follow@example.com", UserRole.AUTHOR
    )
    post = _publish(client, author, "Writer's public story")
    author_id = str(post["author"]["id"])

    self_follow = client.put(
        f"/api/v1/reader/following/{author_id}",
        headers=_headers(author),
    )
    assert self_follow.status_code == 409

    reader = _account(client, "NoPosts", "no.posts@example.com", UserRole.AUTHOR)
    with get_session_factory()() as session:
        user = session.scalar(select(User).where(User.email == "no.posts@example.com"))
        assert user is not None
        no_posts_id = str(user.id)
    hidden_author = client.put(
        f"/api/v1/reader/following/{no_posts_id}",
        headers=_headers(reader),
    )
    assert hidden_author.status_code == 404


def test_admin_reviews_author_requests_and_superadmin_activates_role(
    client: TestClient,
) -> None:
    reader = _account(
        client, "Applicant", "applicant.author@example.com", UserRole.READER
    )
    admin = _account(client, "Admin", "admin.author@example.com", UserRole.ADMIN)
    superadmin = _account(
        client, "Root", "root.author@example.com", UserRole.SUPER_ADMIN
    )
    motivation = (
        "I want to publish practical essays about local libraries, reading, "
        "and the people building welcoming community spaces."
    )
    submission = client.post(
        "/api/v1/author-applications",
        headers=_headers(reader),
        json={"motivation": motivation},
    )
    assert submission.status_code == 201, submission.text
    application_id = submission.json()["id"]
    assert submission.json()["status"] == "pending"
    assert client.post(
        "/api/v1/author-applications",
        headers=_headers(reader),
        json={"motivation": motivation},
    ).status_code == 409

    assert client.get("/api/v1/author-applications").status_code == 401
    assert client.get(
        "/api/v1/author-applications", headers=_headers(reader)
    ).status_code == 403
    pending = client.get(
        "/api/v1/author-applications", headers=_headers(admin)
    )
    assert pending.status_code == 200
    assert [item["id"] for item in pending.json()["items"]] == [application_id]
    assert client.patch(
        f"/api/v1/author-applications/{application_id}/review",
        headers=_headers(reader),
        json={"decision": "approved"},
    ).status_code == 403

    approved = client.patch(
        f"/api/v1/author-applications/{application_id}/review",
        headers=_headers(admin),
        json={"decision": "approved", "review_notes": "Welcome to ANDIKA."},
    )
    assert approved.status_code == 200, approved.text
    assert approved.json()["status"] == "approved"
    assert approved.json()["reviewer"]["username"] == "Admin"
    assert client.get(
        "/api/v1/author-applications/mine", headers=_headers(reader)
    ).json()["status"] == "approved"
    assert client.patch(
        f"/api/v1/access-control/users/{_user_id('applicant.author@example.com')}/role",
        headers=_headers(admin),
        json={"role": "author"},
    ).status_code == 403

    assigned = client.patch(
        f"/api/v1/access-control/users/{_user_id('applicant.author@example.com')}/role",
        headers=_headers(superadmin),
        json={"role": "author"},
    )
    assert assigned.status_code == 200, assigned.text
    with get_session_factory()() as session:
        application = session.get(AuthorApplication, UUID(application_id))
        assert application is not None
        assert application.status is AuthorApplicationStatus.ACTIVATED
        assert application.activated_at is not None

    audit = client.get(
        "/api/v1/access-control/audit", headers=_headers(superadmin)
    )
    assert audit.status_code == 200
    assert "author_application_reviewed" in {
        item["action"] for item in audit.json()["items"]
    }


def _user_id(email: str) -> str:
    with get_session_factory()() as session:
        user = session.scalar(select(User).where(User.email == email))
        assert user is not None
        return str(user.id)
