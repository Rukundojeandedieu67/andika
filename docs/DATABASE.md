# Database

ANDIKA uses PostgreSQL in normal development and production. Tests may use SQLite only when `ENVIRONMENT=test`. SQLAlchemy models and Alembic migrations are the schema implementation.

## Migrations

Migrations live in `backend/alembic/versions/`. Apply all migrations:

```powershell
cd backend
.\.venv\Scripts\alembic.exe upgrade head
```

Create a migration after changing models:

```powershell
.\.venv\Scripts\alembic.exe revision --autogenerate -m "describe change"
```

Review generated SQL and commit migration plus model changes. API startup does not migrate or create tables. The Render Blueprint runs `alembic upgrade head` once in a Docker pre-deploy command; this applies all pending revisions before the API is released and avoids concurrent migration attempts from scaled API replicas.

## Main tables

| Area | Tables |
|---|---|
| Accounts | `users`, `auth_sessions`, `password_reset_tokens`, `email_verification_tokens` |
| Reader | `post_bookmarks`, `author_follows`, `author_applications` |
| Content | `posts`, `post_revisions`, `post_redirects`, `categories`, `tags`, many-to-many post/tag and post/category state |
| Comments | `comments`, `comment_reports` |
| Media | `media`, `media_variants` |
| Publications | `publications`, `publication_memberships`, `publication_invitations`, `publication_audit_logs`, `editorial_events` |
| Notifications | `notifications`, `notification_preferences`, `notification_deliveries` |
| Discovery | `article_views`, `search_events` |
| Chat | `conversations`, `chat_messages` |
| Operations | `moderation_logs` |

The current implementation contains 35 SQLAlchemy table declarations. See [the data model diagram](diagrams/data-model.md).

## Important relationships

- A user owns posts through `author_id` and may own media.
- Posts belong optionally to a publication and support category/tag associations.
- Post revisions preserve prior content and publication redirects preserve old slugs.
- Comments belong to posts and users; replies are limited to root comments by service rules.
- Comment reports belong to comments and reporters.
- Media has variant records for original, large, medium, and thumbnail delivery.
- Publications own memberships, invitations, audit logs, and editorial events.
- Auth sessions and opaque verification/reset records belong to users.
- Bookmarks connect readers to posts; follows connect readers to authors. Both
  have unique ownership pairs and cascade when either account or article is deleted.
- Author applications are unique per applicant while pending or awaiting
  super-administrator activation. Administrator decisions are included in the
  access-control audit history.

## Constraints and behavior

- Usernames and emails are unique with normalized username keys.
- Slug uniqueness is enforced for categories, tags, posts, and publications.
- Platform roles are `reader`, `author`, `moderator`, `administrator`, and
  `super_administrator`.
- Many delete operations are soft deletes or relationship clearing, not row erasure.
- Article view deduplication uses `X-Visitor-Id`, account identity, source, and `VIEW_DEDUP_HOURS`.
- The latest analytics migration adds indexes for author/publication status and date ranges.

## Supabase PostgreSQL

Use the Supabase pooler URL for Render if direct IPv4/IPv6 connectivity is unavailable. Encode password characters. A psycopg URL should use `sslmode=require`. Port `6543` is recognized for transaction-pooler configuration.

Production rejects the development database default and weak passwords. See [DEPLOYMENT.md](DEPLOYMENT.md) and [ENVIRONMENT.md](ENVIRONMENT.md).
