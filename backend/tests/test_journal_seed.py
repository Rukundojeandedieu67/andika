"""Idempotent ANDIKA Journal setup."""

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.database.session import get_session_factory
from app.models.category import Category
from app.models.post import Post, PostStatus
from app.models.publication import PublicationMembership
from app.models.user import User, UserRole
from app.services.journal_seed_service import (
    CATEGORIES,
    JOURNAL_DESCRIPTION,
    JOURNAL_SLUG,
    LAUNCH_ARTICLE_CONTENT,
    LAUNCH_ARTICLE_IMAGES,
    LAUNCH_TOPICS,
    ensure_journal,
    ensure_public_launch_articles,
)


def test_journal_setup_is_idempotent_and_preserves_existing_settings(
    client: TestClient,
) -> None:
    response = client.post(
        "/api/v1/auth/register",
        json={
            "username": "JournalOwner",
            "email": "journal.owner@example.com",
            "password": "Sup3rSecret12",
            "password_confirm": "Sup3rSecret12",
        },
    )
    assert response.status_code == 201, response.text

    session = get_session_factory()()
    try:
        owner = session.scalar(select(User).where(User.email == "journal.owner@example.com"))
        assert owner is not None
        publication = ensure_journal(session, owner)
        assert publication.slug == JOURNAL_SLUG
        assert publication.description == JOURNAL_DESCRIPTION
        assert publication.requires_review is True
        session.commit()

        publication.description = "An editor has customized the Journal profile."
        publication.requires_review = False
        session.commit()

        same_publication = ensure_journal(session, owner)
        session.commit()

        assert same_publication.id == publication.id
        assert same_publication.description == "An editor has customized the Journal profile."
        assert same_publication.requires_review is False
        assert session.scalar(
            select(Category.id).where(Category.slug == "technology-innovation")
        )
        assert session.scalar(
            select(Category.id).where(Category.slug == "digital-transformation")
        )
        assert session.scalar(
            select(Post.id).where(
                Post.publication_id == publication.id,
                Post.status == PostStatus.DRAFT,
            )
        )
        assert len(
            session.scalars(
                select(PublicationMembership).where(
                    PublicationMembership.publication_id == publication.id
                )
            ).all()
        ) == 1
        assert len(CATEGORIES) == 10
        assert len(LAUNCH_TOPICS) == 10
        topics = session.scalars(
            select(Post).where(Post.publication_id == publication.id)
        ).all()
        assert len(topics) == 10
        assert {post.title for post in topics} == {title for title, _ in LAUNCH_TOPICS}
        assert all(post.status is PostStatus.DRAFT and post.content == "" for post in topics)
    finally:
        session.close()


def test_public_launch_articles_are_anonymous_and_preserve_private_edits(
    client: TestClient,
) -> None:
    response = client.post(
        "/api/v1/auth/register",
        json={
            "username": "ImageSeedOwner",
            "email": "image.seed.owner@example.com",
            "password": "Sup3rSecret12",
            "password_confirm": "Sup3rSecret12",
        },
    )
    assert response.status_code == 201, response.text

    session = get_session_factory()()
    try:
        owner = session.scalar(
            select(User).where(User.email == "image.seed.owner@example.com")
        )
        assert owner is not None
        publication = ensure_journal(session, owner)
        topics = session.scalars(
            select(Post)
            .where(Post.publication_id == publication.id)
            .order_by(Post.created_at.asc())
        ).all()
        custom = topics[0]
        custom.content = "This is an author's private work in progress."
        custom.featured_image = "https://cdn.example/custom-cover.jpg"
        custom.excerpt = "An author's own excerpt."
        owner.role = UserRole.ADMIN
        published = ensure_public_launch_articles(session, owner)
        session.commit()

        assert len(published) == len(LAUNCH_TOPICS) - 1
        assert custom.status is PostStatus.DRAFT
        assert custom.content == "This is an author's private work in progress."
        assert custom.featured_image == "https://cdn.example/custom-cover.jpg"
        assert custom.excerpt == "An author's own excerpt."

        article = next(post for post in published if post.title == LAUNCH_TOPICS[1][0])
        assert article.status is PostStatus.PUBLISHED
        assert article.content == LAUNCH_ARTICLE_CONTENT[article.title]
        assert article.featured_image == LAUNCH_ARTICLE_IMAGES[article.title][1]
        assert article.published_at is not None

        article.status = PostStatus.DRAFT
        article.published_at = None
        session.commit()
        assert ensure_public_launch_articles(session, owner) == []
        session.commit()

        public_list = client.get("/api/v1/posts")
        assert public_list.status_code == 200
        assert public_list.json()["total"] == len(LAUNCH_TOPICS) - 2
        assert client.get(f"/api/v1/posts/{custom.slug}").status_code == 404

        visible = public_list.json()["items"][0]
        detail = client.get(f"/api/v1/posts/{visible['slug']}")
        assert detail.status_code == 200
        assert "email" not in detail.json()["author"]
        assert "role" not in detail.json()["author"]

        search = client.get(
            "/api/v1/search",
            params={"q": "Artificial Intelligence", "type": "articles"},
        )
        assert search.status_code == 200
        assert search.json()["articles"]["total"] == 1

        category = client.get("/api/v1/categories/artificial-intelligence/posts")
        assert category.status_code == 200
        assert category.json()["total"] == 1

        authors = client.get("/api/v1/discovery/authors")
        assert authors.status_code == 200
        assert authors.json()["total"] == 1
    finally:
        session.close()
