# Deployment

ANDIKA deploys as a Vercel frontend, a Render Docker API, a Render notification worker, Supabase PostgreSQL, and private Supabase Storage. See [deployment architecture](diagrams/deployment-architecture.md).

## Supabase PostgreSQL

1. Create a Supabase project.
2. Copy the PostgreSQL connection URL. Prefer the Session pooler for Render if direct network reachability fails.
3. URL-encode special password characters and add `sslmode=require` where appropriate.
4. Set Render `DATABASE_URL` to `postgresql+psycopg://...`.

The application accepts `postgresql://` and normalizes it. Production rejects the development default and weak passwords. Port `6543` enables no-prepare mode for psycopg.

## Supabase Storage

Create a private bucket such as `andika-media`. Set server-only Render variables:

```dotenv
STORAGE_PROVIDER=supabase
MEDIA_DELIVERY=private
SUPABASE_URL=https://<project-ref>.supabase.co
SUPABASE_SERVICE_ROLE_KEY=<server-only-service-role-key>
SUPABASE_STORAGE_BUCKET=andika-media
```

Do not expose the service-role key in Vercel or source. Public bucket delivery is not a supported Supabase production mode.

## Render API and worker

`render.yaml` defines `andika-api`, `andika-notifications`, and `andika-production`.

- API Docker context: `backend`
- Dockerfile: `backend/Dockerfile`
- Pre-deploy command: `alembic upgrade head`
- API health check: `/api/v1/health`
- Worker command: `python -m app.workers.notification_worker`

Required Render values include `DATABASE_URL`, `JWT_SECRET_KEY`, `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, `SUPABASE_STORAGE_BUCKET`, `PUBLIC_APP_URL`, `CORS_ORIGINS`, and `ALLOWED_HOSTS`. The Blueprint sets production, disables debug, enables Supabase private storage, and sets the refresh cookie to SameSite=None.

For a first administrator, set `BOOTSTRAP_SUPER_ADMIN=true` with `SUPER_ADMIN_EMAIL`, `SUPER_ADMIN_USERNAME`, optional `SUPER_ADMIN_FULL_NAME`, and `SUPER_ADMIN_PASSWORD` for initial setup. Startup creates or promotes the account. Disable bootstrap and remove `SUPER_ADMIN_PASSWORD` immediately afterward. Public registration still cannot create elevated roles.

After migrations, API startup also checks for an active administrator and
idempotently publishes the untouched ANDIKA starter articles. This does not
require an additional Render variable. Existing edited drafts remain private,
and articles that are later unpublished, archived, or deleted are not
republished by a restart. Public visitors can read published articles and use
search, author, and category pages without an account; private drafts and
account-only fields remain protected by the public API responses.

## Database migrations

Startup does not create or migrate tables. For each migration change:

```powershell
cd backend
.\.venv\Scripts\alembic.exe revision --autogenerate -m "describe change"
.\.venv\Scripts\alembic.exe upgrade head
.\.venv\Scripts\alembic.exe current
```

Back up PostgreSQL and test migrations in staging before production. Render's pre-deploy command blocks the web release if migrations fail.

## Vercel frontend

Set the project root to `frontend` and configure:

- install: `npm ci --include=dev`
- build: `npm run build`
- output: `dist`

`frontend/vercel.json` also rewrites SPA paths to `/index.html`.

Set the production environment variable:

```dotenv
VITE_API_BASE_URL=https://andika-api.onrender.com/api/v1
```

Use the real Render API hostname or custom domain. VITE variables are public.

## Cross-origin authentication

Use HTTPS. Set `PUBLIC_APP_URL` to the exact Vercel origin and `CORS_ORIGINS` to the same origin. Set `ALLOWED_HOSTS` to the Render API hostname and custom API domains. Set `REFRESH_COOKIE_SAMESITE=none` for Vercel-to-Render cross-site cookies.

The refresh cookie is HttpOnly, Secure in production, and scoped to `/api/v1/auth`.

## SMTP

Configure `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `SMTP_FROM_EMAIL`, and `SMTP_USE_TLS` for account and notification email. If SMTP is absent, the API and worker preserve explicit not-configured behavior rather than claiming delivery succeeded.

## Verification

After deployment verify:

1. `GET /api/v1/health`
2. `GET /api/v1/health/database`
3. `/docs` and `/api/v1/openapi.json`
4. registration (email verification is optional)
5. login, refresh, and logout
6. private media upload and signed delivery
7. CORS from the Vercel origin
8. notification worker logs
