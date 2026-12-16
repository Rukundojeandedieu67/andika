# Roadmap

## Implemented

- FastAPI API and React/Vite frontend
- PostgreSQL, SQLAlchemy, and Alembic
- Reader, author, and administrator authorization
- Access JWTs and rotating refresh sessions
- Password reset and email verification
- Article lifecycle, revisions, redirects, and publication editorial workflow
- Categories, tags, comments, reports, media, notifications, search, analytics, chats, and moderation
- Local, S3, and Supabase storage
- Render, Vercel, and Supabase configuration

## Verification backlog

- Provision real Supabase PostgreSQL and private Storage resources.
- Configure SMTP and verify mail delivery.
- Verify cross-origin cookie refresh and worker deployment on Render.
- Smoke-test migrations and media signed URLs in staging.
- Repeat health, authentication, upload, and article smoke tests in production.

## Quality backlog

- Add CI for tests, lint, build, and migrations.
- Add coverage thresholds and browser end-to-end tests.
- Add dependency/container scanning.
- Publish a vulnerability-disclosure policy and security contact.
- Add backup/restore and incident-response runbooks.
- Add observability, alerts, and load/rate-limit tests.
- Add OpenAPI contract tests.

Unimplemented product ideas should not be documented as available features until code and tests exist.
