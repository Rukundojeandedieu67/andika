"""Idempotent initial content for the ANDIKA Journal publication."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.database.rls import set_rls_identity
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
from app.models.user import User, UserRole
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

LAUNCH_ARTICLE_IMAGES = {
    "Welcome to ANDIKA: A New Space for Ideas and Knowledge": (
        "A welcoming image for a new space for ideas and knowledge.",
        "https://images.unsplash.com/photo-1519681393784-d120267933ba?auto=format&fit=crop&w=1400&q=85",
    ),
    "Why Digital Skills Matter in Today's World": (
        "A visual introduction to digital skills and lifelong learning.",
        "https://images.unsplash.com/photo-1516321318423-f06f85e504b3?auto=format&fit=crop&w=1400&q=85",
    ),
    "Understanding Artificial Intelligence: A Beginner's Guide": (
        "A visual introduction to the ideas behind artificial intelligence.",
        "https://images.unsplash.com/photo-1677442136019-21780ecad995?auto=format&fit=crop&w=1400&q=85",
    ),
    "How to Start Your Journey in Software Development": (
        "A workspace for taking the first steps in building software.",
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

LAUNCH_ARTICLE_CONTENT = {
    LAUNCH_TOPICS[0][0]: (
        "ANDIKA is a place for people who want to turn ideas and experience into "
        "useful stories. A good blog post does not need to be grand; it needs a "
        "clear point, a curious reader, and enough care to make the subject easier "
        "to understand.\n\n"
        "## Start with one idea\n\n"
        "Choose a question you have explored, a lesson you learned, or a perspective "
        "you can explain from experience. Give the piece a focused title, introduce "
        "the context, and guide readers through the reasoning rather than assuming "
        "they already know it.\n\n"
        "## Make room for readers\n\n"
        "Use headings to create a path through longer work. Explain unfamiliar "
        "terms, link to sources when you make factual claims, and finish with the "
        "thought you want readers to carry forward. ANDIKA is built to help writers "
        "publish that work and help readers find it."
    ),
    LAUNCH_TOPICS[1][0]: (
        "Digital skills are less about mastering every new tool and more about "
        "being able to learn, evaluate information, and solve problems with the "
        "tools available. Those habits help people participate confidently in "
        "work, education, and community life.\n\n"
        "## Build practical foundations\n\n"
        "Start with everyday tasks: communicate clearly online, organize files, "
        "recognize suspicious messages, and protect account access with unique "
        "passwords and multifactor authentication. Then choose a tool that supports "
        "a real goal and practice with a small project.\n\n"
        "## Keep learning deliberately\n\n"
        "Technology changes, so curiosity matters more than a checklist of "
        "applications. Ask who made a tool, what information it handles, and "
        "whether it is appropriate for the task. Learning in manageable steps "
        "makes digital confidence more durable."
    ),
    LAUNCH_TOPICS[2][0]: (
        "Artificial intelligence describes a broad set of techniques that let "
        "computer systems perform tasks such as recognizing patterns, generating "
        "text, or making predictions. Different systems work in different ways; "
        "the label alone does not tell you how reliable a result will be.\n\n"
        "## Treat outputs as suggestions\n\n"
        "Generative systems produce responses from patterns learned during "
        "training. They can be useful for brainstorming or summarizing material, "
        "but they can also invent details, miss context, or reflect bias in their "
        "inputs. Check important claims against trustworthy sources.\n\n"
        "## Use judgment and protect people\n\n"
        "Before sharing sensitive information with a tool, understand its privacy "
        "terms. Consider who may be affected by an automated decision and keep a "
        "person accountable for consequential choices. Useful AI practice combines "
        "experimentation with careful review."
    ),
    LAUNCH_TOPICS[3][0]: (
        "Software development is a way to turn a problem into a tool people can "
        "use. Beginners often make faster progress by building a small, complete "
        "project than by trying to learn every language feature before writing "
        "their first program.\n\n"
        "## Choose a small problem\n\n"
        "Pick something familiar: a reading list, a simple budget, or a page that "
        "organizes useful links. Sketch what the user should be able to do, then "
        "build one feature at a time. Read error messages carefully and keep notes "
        "about what changed.\n\n"
        "## Learn the habits behind the code\n\n"
        "Version control, clear names, tests, and short documentation make projects "
        "easier to improve. Ask for feedback, revise the design, and share what you "
        "learned. The goal is not only to make code run, but to make a useful "
        "solution others can understand."
    ),
    LAUNCH_TOPICS[4][0]: (
        "Technology can help communities communicate, learn, access services, and "
        "create new opportunities. Whether it delivers lasting value depends on "
        "how well it fits local needs, resources, languages, and ways of working.\n\n"
        "## Design with people, not assumptions\n\n"
        "Start by listening to the people who will use a service. Test early ideas "
        "with them, make interfaces understandable on available devices, and "
        "consider connectivity and accessibility from the beginning. A technically "
        "impressive product is not useful if people cannot reliably reach it.\n\n"
        "## Plan for care and continuity\n\n"
        "Projects need support after launch: maintenance, training, clear ownership, "
        "and responsible data practices. Local expertise and partnerships help "
        "solutions adapt over time. Progress is strongest when communities can "
        "shape both the technology and the decisions around it."
    ),
    LAUNCH_TOPICS[5][0]: (
        "An idea becomes more useful when it is tested against a real need. Building "
        "a small version helps you learn what is essential, what is confusing, and "
        "which assumptions need to change before investing in a larger solution.\n\n"
        "## Make the first version small\n\n"
        "Write down the problem and who experiences it. Choose one outcome to "
        "improve, then create the simplest version that can demonstrate that "
        "outcome. A sketch, a short article, or a lightweight prototype can all "
        "make an idea concrete enough to discuss.\n\n"
        "## Learn from the result\n\n"
        "Invite people to try the work and ask open questions about their "
        "experience. Record what you observe, revise the project, and share the "
        "reasoning behind your choices. Iteration turns learning into a practice "
        "of building with care."
    ),
    LAUNCH_TOPICS[6][0]: (
        "Data science combines questions, data, and methods to help people make "
        "sense of a situation. The process is not only about choosing a model: "
        "careful problem framing and responsible interpretation matter just as "
        "much as computation.\n\n"
        "## Begin with the question\n\n"
        "Decide what you need to understand and what evidence could answer it. "
        "Check where the data came from, what it leaves out, and whether it is "
        "appropriate to use. Cleaning and documenting data are essential because "
        "small inconsistencies can change a result.\n\n"
        "## Explain uncertainty\n\n"
        "A chart or prediction is not the whole story. Describe assumptions, "
        "limitations, and alternative explanations in language your audience can "
        "follow. Protect personal information and avoid claims the evidence cannot "
        "support. Clear communication makes analysis more useful."
    ),
    LAUNCH_TOPICS[7][0]: (
        "Technology can help a young business communicate with customers, manage "
        "routine work, or deliver a service. The best starting point is not a long "
        "list of tools; it is a clear understanding of the people the business "
        "serves and the problem it aims to solve.\n\n"
        "## Test the need first\n\n"
        "Talk with potential customers and learn how they handle the problem today. "
        "A simple pilot can reveal whether a proposed service is useful before "
        "significant time or money is committed. Choose tools that fit the team's "
        "skills, budget, and operating conditions.\n\n"
        "## Build sustainable routines\n\n"
        "Keep customer information secure, document essential processes, and "
        "measure outcomes that matter to the business. Review costs and ask for "
        "feedback as the product changes. Thoughtful technology supports good "
        "business decisions; it does not replace them."
    ),
    LAUNCH_TOPICS[8][0]: (
        "Knowledge sharing helps useful experience travel beyond the person or "
        "team that first acquired it. Clear notes, examples, and explanations make "
        "it easier for others to learn, contribute, and improve on existing work.\n\n"
        "## Make knowledge easier to use\n\n"
        "Write for a specific reader and give enough context for someone new to "
        "follow the subject. Break complex instructions into steps, define "
        "specialized terms, and include sources so claims can be checked. Invite "
        "questions instead of treating a document as the final word.\n\n"
        "## Share responsibly\n\n"
        "Respect privacy, credit the people whose work informed yours, and "
        "distinguish personal experience from verified fact. Communities grow "
        "stronger when people can contribute corrections and different viewpoints. "
        "Publishing turns individual learning into a resource others can build on."
    ),
    LAUNCH_TOPICS[9][0]: (
        "The future of digital innovation in Rwanda and across Africa will be "
        "shaped by people, institutions, infrastructure, and the choices made "
        "around technology. There is no single path: communities have different "
        "priorities and strengths that deserve to guide their own solutions.\n\n"
        "## Invest in foundations\n\n"
        "Reliable access, relevant education, local research, and supportive "
        "policies make it easier for ideas to grow. Businesses and public "
        "institutions can create better outcomes by working with the people who "
        "will use their services and by sharing what they learn.\n\n"
        "## Keep innovation accountable\n\n"
        "New systems should be evaluated for accessibility, privacy, security, "
        "and long-term maintenance. Local creators need room to experiment and "
        "the support to sustain useful work. A more inclusive digital future is "
        "built through practical collaboration and ongoing learning."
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


def ensure_public_launch_articles(session: Session, owner: User) -> list[Post]:
    """Publish untouched launch prompts once, while preserving editorial changes."""

    if owner.role not in {UserRole.ADMIN, UserRole.SUPER_ADMIN} or not owner.is_active:
        raise ValueError("Public launch articles require an active administrator.")

    if session.get_bind().dialect.name == "postgresql":
        session.execute(text("SELECT pg_advisory_xact_lock(16718, 1)"))

    set_rls_identity(session, owner.id)
    publication = ensure_journal(session, owner)
    categories = _ensure_categories(session)

    published: list[Post] = []
    now = datetime.now(UTC)
    for index, (title, category_slug) in enumerate(LAUNCH_TOPICS):
        existing_posts = session.scalars(
            select(Post)
            .where(Post.title == title)
            .order_by(Post.created_at.asc())
        ).all()
        post = next(
            (item for item in existing_posts if item.publication_id == publication.id),
            None,
        )
        if post is None:
            if existing_posts:
                continue
            base_slug = slugify(title)
            slug = base_slug
            suffix = 2
            while session.scalar(select(Post.id).where(Post.slug == slug)) is not None:
                slug = with_suffix(base_slug, suffix)
                suffix += 1
            category = categories[category_slug]
            post = Post(
                author_id=owner.id,
                publication_id=publication.id,
                editorial_status=EditorialStatus.DRAFT,
                title=title,
                slug=slug,
                content="",
                status=PostStatus.DRAFT,
                is_featured=False,
                allow_comments=True,
                reading_time=0,
                category_id=category.id,
                author=owner,
                publication=publication,
                category=category,
            )
            session.add(post)
            session.flush()
        if post.deleted_at is not None:
            continue
        if (
            post.status is not PostStatus.DRAFT
            or post.published_at is not None
            or post.content.strip()
        ):
            continue

        excerpt, image_url = LAUNCH_ARTICLE_IMAGES[title]
        post.excerpt = post.excerpt or excerpt
        if post.featured_image_id is None and post.featured_image is None:
            post.featured_image = image_url
        post.category_id = post.category_id or categories[category_slug].id
        post.content = LAUNCH_ARTICLE_CONTENT[title]
        post.reading_time = max(1, (len(post.content.split()) + 199) // 200)
        post.is_featured = index < 3
        post.meta_title = post.meta_title or title[:70]
        post.meta_description = post.meta_description or excerpt[:160]

        if (
            publication.status is not PublicationStatus.ACTIVE
            or publication.visibility is not PublicationVisibility.PUBLIC
            or publication.deleted_at is not None
        ):
            post.publication = None
            post.publication_id = None
            post.editorial_status = None
        else:
            post.editorial_status = EditorialStatus.PUBLISHED
        post.status = PostStatus.PUBLISHED
        post.published_at = now
        post.updated_at = now
        assign_search_document(post)
        published.append(post)

    session.flush()
    return published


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
