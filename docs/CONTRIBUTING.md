# Contributing

## Setup

Follow [DEVELOPMENT.md](DEVELOPMENT.md). Create a branch, configure PostgreSQL and environment files, apply migrations, and run baseline tests before changing code.

## Git workflow

- Use descriptive branch names such as `fix/comment-report-status`.
- Keep commits focused and reviewable.
- Never commit `.env`, node modules, virtual environments, build outputs, private media, or credentials.
- Rebase or merge according to repository policy.
- Rerun tests after conflict resolution.

## Coding standards

### Python

- Python 3.11 compatibility.
- Ruff lint and formatting should pass.
- Keep endpoints responsible for HTTP, services responsible for domain behavior, and repositories/models responsible for persistence.
- Use Pydantic v2 contracts and SQLAlchemy mapped types.
- Return stable public errors and log internals without secrets.

### React/TypeScript

- React 19, TypeScript, and existing UI/service patterns.
- ESLint and TypeScript/Vite builds must pass.
- Keep access tokens in memory and refresh tokens in HttpOnly cookies.
- Add focused component tests for behavior changes.

## Database and API changes

For schema changes, update models, generate and review an Alembic migration, test it against PostgreSQL, and update [DATABASE.md](DATABASE.md).

For API changes, update Pydantic schemas, endpoint tests, OpenAPI-visible summaries, and [API.md](API.md). Update frontend calls and authentication behavior if affected.

## Pull requests

Include purpose, implementation summary, test commands/results, migration status, environment changes, security implications, and documentation updates.
