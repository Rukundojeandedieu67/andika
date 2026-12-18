"""Idempotent ANDIKA Journal setup."""

from app.database.session import get_session_factory
from app.models.category import Category
from app.models.post import Post, PostStatus
from app.models.publication import PublicationMembership
from app.models.user import User
from app.services.journal_seed_service import (
    CATEGORIES,
    DEVELOPMENT_DRAFT_IMAGES,
    JOURNAL_DESCRIPTION,
    JOURNAL_SLUG,
    LAUNCH_TOPICS,
    ensure_development_draft_images,
    ensure_journal,
)
from fastapi.testclient import TestClient
from sqlalchemy import select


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


def test_development_draft_images_are_added_without_publishing_or_overwriting(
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
            select(Post).where(Post.publication_id == publication.id)
        ).all()
        custom = topics[0]
        custom.featured_image = "https://cdn.example/custom-cover.jpg"
        custom.excerpt = "An author's own excerpt."
        ensure_development_draft_images(session, publication)
        session.commit()

        assert custom.featured_image == "https://cdn.example/custom-cover.jpg"
        assert custom.excerpt == "An author's own excerpt."
        for post in topics[1:]:
            expected_excerpt, expected_image = DEVELOPMENT_DRAFT_IMAGES[post.title]
            assert post.featured_image == expected_image
            assert post.excerpt == expected_excerpt
            assert post.status is PostStatus.DRAFT
            assert post.published_at is None
    finally:
        session.close()
