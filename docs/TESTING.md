# Testing

## Backend

Pytest tests live in `backend/tests/` and are configured by `backend/pytest.ini`.

```powershell
cd backend
.\.venv\Scripts\pytest.exe
.\.venv\Scripts\ruff.exe check app tests
```

The suite covers auth/security, database, health, posts, publications, comments, media/Supabase, categories/tags, analytics, search, chats, notifications, and application setup.

Use focused runs during development:

```powershell
.\.venv\Scripts\pytest.exe tests/test_auth.py
.\.venv\Scripts\pytest.exe tests/test_posts.py -q
```

## Frontend

Vitest and Testing Library tests live in `frontend/src/test/`.

```powershell
cd frontend
npm run test
npm run build
npm run lint
```

## Quality gates

Before review:

1. Run affected tests.
2. Run the complete backend and frontend suites.
3. Run Ruff, ESLint, and production builds.
4. Apply migrations to an isolated PostgreSQL database.
5. Exercise refresh/logout and media delivery when changed.
6. Verify configuration validation and documentation links.

## Gaps

No coverage threshold or report is configured. No CI workflow is visible in the repository. Browser end-to-end tests are not committed. Browser/auth/media smoke tests remain manual until CI and end-to-end tooling are added.
