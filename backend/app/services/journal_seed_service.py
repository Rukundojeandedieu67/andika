"""Idempotent initial content for the ANDIKA Journal publication."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.category import Category
from app.models.editorial import EditorialStatus
from app.models.post import Post, PostStatus
from app.models.publication import (
    MembershipRole,
    MembershipStatus,
    Publication,
    PublicationMembership,
    PublicationStatus,
    PublicationVisibility,
)
from app.models.user import User
from app.services.search_text import assign_search_document
from app.services.slug import slugify, with_suffix

JOURNAL_SLUG = "andika-journal"
JOURNAL_NAME = "ANDIKA Journal"
JOURNAL_TAGLINE = "Ideas Worth Sharing. Knowledge Worth Building."
JOURNAL_DESCRIPTION = (
    f"{JOURNAL_TAGLINE} ANDIKA Journal is a digital knowledge and publishing "
    "platform dedicated to sharing ideas, technology, education, research, "
    "innovation, entrepreneurship, and meaningful stories. It brings writers "
    "and readers together to exchange knowledge, document experiences, explore "
    "emerging technologies, and inspire positive change."
)

CATEGORIES = (
    ("Technology & Innovation", "Technology, invention, and ideas shaping what comes next."),
    ("Artificial Intelligence", "Practical and thoughtful perspectives on artificial intelligence."),
    ("Software Development", "Software engineering, programming, and building digital products."),
    ("Education & Learning", "Learning experiences, education, and skills development."),
    ("Business & Entrepreneurship", "Entrepreneurship, business, and sustainable innovation."),
    ("Research & Knowledge", "Research, evidence, and knowledge sharing."),
    ("Data Science", "Data, analytics, and their real-world applications."),
    ("Society & Culture", "Technology, people, communities, and culture."),
    ("Personal Stories", "First-person experiences and lessons learned."),
    ("Digital Transformation", "How organizations and communities adapt through technology."),
)

LAUNCH_TOPICS = (
    ("Welcome to ANDIKA: A New Space for Ideas and Knowledge", "research-knowledge"),
    ("Why Digital Skills Matter in Today's World", "education-learning"),
    ("Understanding Artificial Intelligence: A Beginner's Guide", "artificial-intelligence"),
    ("How to Start Your Journey in Software Development", "software-development"),
    ("The Role of Technology in Transforming African Communities", "society-culture"),
    ("From Learning to Building: Turning Ideas into Real Projects", "technology-innovation"),
    ("Understanding Data Science and Its Real-World Applications", "data-science"),
    ("How Young Entrepreneurs Can Use Technology to Build Businesses", "business-entrepreneurship"),
    ("The Importance of Knowledge Sharing in Digital Communities", "research-knowledge"),
    ("The Future of Digital Innovation in Rwanda and Africa", "digital-transformation"),
)

DEVELOPMENT_DRAFT_IMAGES = {
    "Welcome to ANDIKA: A New Space for Ideas and Knowledge": (
        "A welcoming editorial image for the ANDIKA Journal's first drafts.",
        "https://images.unsplash.com/photo-1519681393784-d120267933ba?auto=format&fit=crop&w=1400&q=85",
    ),
    "Why Digital Skills Matter in Today's World": (
        "A visual starting point for exploring digital skills and lifelong learning.",
        "https://images.unsplash.com/photo-1516321318423-f06f85e504b3?auto=format&fit=crop&w=1400&q=85",
    ),
    "Understanding Artificial Intelligence: A Beginner's Guide": (
        "A visual introduction to the ideas behind artificial intelligence.",
        "https://images.unsplash.com/photo-1677442136019-21780ecad995?auto=format&fit=crop&w=1400&q=85",
    ),
    "How to Start Your Journey in Software Development": (
        "A writing prompt for first steps in building software.",
        "https://images.unsplash.com/photo-1498050108023-c5249f4df085?auto=format&fit=crop&w=1400&q=85",
    ),
    "The Role of Technology in Transforming African Communities": (
        "A visual prompt about technology, people, and community change.",
        "https://images.unsplash.com/photo-1518770660439-4636190af475?auto=format&fit=crop&w=1400&q=85",
    ),
    "From Learning to Building: Turning Ideas into Real Projects": (
        "A starting image for turning knowledge into practical projects.",
        "https://images.unsplash.com/photo-1522071820081-009f0129c71c?auto=format&fit=crop&w=1400&q=85",
    ),
    "Understanding Data Science and Its Real-World Applications": (
        "A visual prompt for stories about data and real-world decisions.",
        "https://images.unsplash.com/photo-1551288049-bebda4e38f71?auto=format&fit=crop&w=1400&q=85",
    ),
    "How Young Entrepreneurs Can Use Technology to Build Businesses": (
        "A visual starting point for entrepreneurship and collaboration.",
        "https://images.unsplash.com/photo-1556761175-b413da4baf72?auto=format&fit=crop&w=1400&q=85",
    ),
    "The Importance of Knowledge Sharing in Digital Communities": (
        "A prompt for writing about shared knowledge and learning together.",
        "https://images.unsplash.com/photo-1456324504439-367cee3b3c32?auto=format&fit=crop&w=1400&q=85",
    ),
    "The Future of Digital Innovation in Rwanda and Africa": (
        "A visual starting point for imagining Africa's digital future.",
        "https://images.unsplash.com/photo-1451187580459-43490279c0fa?auto=format&fit=crop&w=1400&q=85",
    ),
}


def ensure_journal(session: Session, owner: User) -> Publication:
    """Create missing Journal setup without overwriting existing editorial choices."""

    publication = session.scalar(
        select(Publication).where(Publication.slug == JOURNAL_SLUG)
    )
    if publication is None:
        categories = _ensure_categories(session)
        publication = Publication(
            name=JOURNAL_NAME,
            slug=JOURNAL_SLUG,
            description=JOURNAL_DESCRIPTION,
            owner_id=owner.id,
            visibility=PublicationVisibility.PUBLIC,
            status=PublicationStatus.ACTIVE,
            requires_review=True,
            editors_can_invite=True,
        )
        session.add(publication)
        session.flush()
        session.add(
            PublicationMembership(
                publication_id=publication.id,
                user_id=owner.id,
                role=MembershipRole.OWNER,
                status=MembershipStatus.ACTIVE,
                joined_at=publication.created_at,
            )
        )
        session.flush()
        _ensure_launch_topics(session, publication, owner, categories)
    return publication


def ensure_development_draft_images(
    session: Session, publication: Publication
) -> None:
    """Add remote preview images to untouched launch drafts in development only."""

    for title, _ in LAUNCH_TOPICS:
        post = session.scalar(
            select(Post).where(
                Post.publication_id == publication.id,
                Post.title == title,
                Post.deleted_at.is_(None),
            )
        )
        if (
            post is None
            or post.status is not PostStatus.DRAFT
            or post.featured_image is not None
            or post.featured_image_id is not None
        ):
            continue
        excerpt, image_url = DEVELOPMENT_DRAFT_IMAGES[title]
        post.featured_image = image_url
        if post.excerpt is None:
            post.excerpt = excerpt
        assign_search_document(post)
    session.flush()


def _ensure_categories(session: Session) -> dict[str, Category]:
    categories: dict[str, Category] = {}
    for name, description in CATEGORIES:
        category = session.scalar(
            select(Category).where(Category.name_key == name.casefold())
        )
        if category is None:
            base_slug = slugify(name)
            slug = base_slug
            suffix = 2
            while session.scalar(select(Category.id).where(Category.slug == slug)):
                slug = with_suffix(base_slug, suffix)
                suffix += 1
            category = Category(
                name=name,
                name_key=name.casefold(),
                slug=slug,
                description=description,
                is_active=True,
            )
            session.add(category)
            session.flush()
        categories[slugify(name)] = category
    return categories


def _ensure_launch_topics(
    session: Session,
    publication: Publication,
    author: User,
    categories: dict[str, Category],
) -> None:
    for title, category_slug in LAUNCH_TOPICS:
        if session.scalar(
            select(Post.id).where(
                Post.publication_id == publication.id,
                Post.title == title,
                Post.deleted_at.is_(None),
            )
        ) is not None:
            continue
        base_slug = slugify(title)
        slug = base_slug
        suffix = 2
        while session.scalar(select(Post.id).where(Post.slug == slug)) is not None:
            slug = with_suffix(base_slug, suffix)
            suffix += 1
        category = categories.get(category_slug)
        post = Post(
            author_id=author.id,
            publication_id=publication.id,
            editorial_status=EditorialStatus.DRAFT,
            title=title,
            slug=slug,
            content="",
            status=PostStatus.DRAFT,
            is_featured=False,
            allow_comments=True,
            reading_time=0,
            category_id=None if category is None else category.id,
            author=author,
            publication=publication,
            category=category,
        )
        assign_search_document(post)
        session.add(post)
    session.flush()
