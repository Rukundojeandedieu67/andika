# Production deployment

## Architecture

- **Frontend:** React 19 + Vite in `frontend/`, deployed independently to Vercel.
- **API:** FastAPI in `backend/app/`, deployed as a Docker web service on Render.
- **Data:** SQLAlchemy models and Alembic migrations in the backend, using Supabase PostgreSQL.
- **Media:** the backend storage adapter writes to a private Supabase Storage bucket and returns short-lived signed URLs after the existing access checks.
- **Email notifications:** the existing queue worker runs as a separate Render background worker. It shares the API's database and email configuration.

API docs remain available in production at `/docs`, `/redoc`, and
`/api/v1/openapi.json`. The process health check is `/api/v1/health`; database
readiness is checked separately at `/api/v1/health/database`.

## Local development

Use Python 3.11 and Node.js 20 or later. Start PostgreSQL and create local
environment files from the examples:

```powershell
cd backend
copy .env.example .env
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\alembic.exe upgrade head
.\.venv\Scripts\uvicorn.exe app.main:app --reload
```

In another terminal:

```powershell
cd frontend
copy .env.example .env
npm ci
npm run dev
```

The Vite development server proxies `/api` to `http://127.0.0.1:8000`. Keep
`VITE_API_BASE_URL=/api/v1` locally so the refresh cookie stays same-site.

The local templates are [`backend/.env.example`](../backend/.env.example) and
[`frontend/.env.example`](../frontend/.env.example). They are safe to commit;
the generated `.env` files are ignored by Git.

## Environment variables

### Render API and worker

Configure these values in the Render `andika-production` environment group (the
Blueprint uses `sync: false` to request dashboard values where applicable):

Use [`backend/.env.production.example`](../backend/.env.production.example) as
a fill-in reference for Render. Replace the `replace-me` values with your
project's actual connection details and secrets in Render's dashboard, except
`JWT_SECRET_KEY` when using the Blueprint; do not commit a completed file. The
Blueprint generates that key for you.
If you deploy without the Blueprint, generate a random secret of at least 32
characters for that setting.

| Variable | Required value |
| --- | --- |
| `ENVIRONMENT` | `production` |
| `DEBUG` | `false` |
| `DATABASE_URL` | Supabase PostgreSQL URL with SSL enabled |
| `JWT_SECRET_KEY` | Render-generated secret of at least 32 characters |
| `STORAGE_PROVIDER` | `supabase` |
| `SUPABASE_URL` | Supabase project URL |
| `SUPABASE_SERVICE_ROLE_KEY` | Supabase service-role key; backend only |
| `SUPABASE_STORAGE_BUCKET` | Private Storage bucket name |
| `MEDIA_DELIVERY` | `private` |
| `PUBLIC_APP_URL` | Production Vercel site origin, without a path |
| `CORS_ORIGINS` | Comma-separated exact frontend origins |
| `ALLOWED_HOSTS` | Render API host, plus any configured API custom domain |
| `REFRESH_COOKIE_SAMESITE` | `none` for Vercel-to-Render cross-site cookies |

Render supplies `PORT`. `WEB_CONCURRENCY` is set to `2` by the web-service
Blueprint. Configure `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`,
`SMTP_PASSWORD`, `SMTP_FROM_EMAIL`, and `SMTP_USE_TLS` if account and queued
notification email should be delivered. Without SMTP, the API preserves its
existing explicit "delivery not configured" behavior.

### Vercel frontend

Set this build environment variable for Production and any Preview deployment
that should use the API:

The [`frontend/.env.production.example`](../frontend/.env.production.example)
file shows the expected format. Set the value in Vercel, not in source control.

```text
VITE_API_BASE_URL=https://andika-api.onrender.com/api/v1
```

Use the actual Render API URL if the service name or custom domain differs.
`VITE_` variables are public browser configuration; never put the database URL,
JWT signing key, SMTP password, or Supabase service-role key in Vercel.

## Supabase PostgreSQL

1. Create a Supabase project and use the database password from its database
   settings. Do not commit the URL or password.
2. Prefer the **Session pooler** connection string for a long-running Render
   process when Render cannot reach the project's direct IPv6 endpoint. Use the
   displayed pooler host, port `5432`, database/user values, and
   `?sslmode=require`.
3. Use a direct connection when the Render network can reach it. The app uses
   psycopg 3 and SQLAlchemy pooling (`pool_pre_ping`, a bounded pool and
   connection timeout).
4. Supabase's **Transaction pooler** (port `6543`) is also supported; the app
   disables psycopg automatic prepared statements for that mode. Use the exact
   pooler username shown by Supabase.
5. Put the complete URL in Render's `DATABASE_URL` setting. The app accepts
   `postgresql://` and normalizes it to `postgresql+psycopg://`.

Keep local and production URLs separate. Migrations use the same
`DATABASE_URL` as the API and use a `NullPool`, so they do not hold a persistent
pool open.

## Supabase Storage

1. Create a **private** bucket in Supabase Storage (for example `andika-media`).
2. Restrict its allowed MIME types to `image/jpeg`, `image/png`, and
   `image/webp`; set its maximum upload size to match `MEDIA_MAX_UPLOAD_BYTES`
   (10 MiB by default).
3. Set `STORAGE_PROVIDER=supabase`, `SUPABASE_URL`,
   `SUPABASE_SERVICE_ROLE_KEY`, and `SUPABASE_STORAGE_BUCKET` in Render.
4. Keep the bucket private and `MEDIA_DELIVERY=private`. The API authorizes
   file access and creates time-limited signed URLs. The service-role key is
   used only by the backend and must never be exposed to the browser.

The existing upload path still validates image bytes, size, and dimensions,
removes EXIF metadata, generates image variants, and records ownership in the
database. Existing S3 and local development adapters remain available.

## Alembic workflow

Application startup never creates tables or runs migrations.

Generate and review a migration locally:

```powershell
cd backend
.\.venv\Scripts\alembic.exe revision --autogenerate -m "describe the schema change"
```

Inspect the generated migration before applying it. Confirm it only includes
intended changes and does not drop or rewrite production data. Apply and check
the local database:

```powershell
.\.venv\Scripts\alembic.exe upgrade head
.\.venv\Scripts\alembic.exe current
.\.venv\Scripts\alembic.exe history
```

Render runs `alembic upgrade head` as the web service's pre-deploy command. The
Blueprint uses a paid Render service plan because pre-deploy commands are not
available on the free web-service plan. A migration failure fails that deploy
before the new web process is started. The separately deployed notification
worker does not run migrations.

For manual production operations, run the same `alembic upgrade head` command
from the backend image or Render shell with the production environment
variables. Run it once per deployment, not once per worker. Take a database
backup before schema changes. To roll back, first review the migration's
`downgrade()` and application compatibility, then run `alembic downgrade -1`.
The Supabase-storage migration refuses to downgrade while Supabase-backed media
rows exist; move those files and update their records before retrying. Do not
delete production rows to force a downgrade.

## Docker

From the repository root, build the backend image:

```powershell
docker build -t andika-api:local -f backend/Dockerfile backend
```

For a local container, provide a backend `.env` whose database host is
`host.docker.internal` (not `localhost`, which would refer to the container):

```powershell
docker run --rm --env-file backend/.env -p 8000:8000 andika-api:local
```

The image runs as an unprivileged user, listens on `0.0.0.0`, honors Render's
`PORT`, and contains application code and migrations but not `.env`, tests,
local uploads, or the developer virtual environment. SIGTERM is passed to
Uvicorn for graceful shutdown.

## Render

1. Create or connect a Render Blueprint using the repository's `render.yaml`.
2. Provide `DATABASE_URL`, Supabase settings, `PUBLIC_APP_URL`, and exact
   `CORS_ORIGINS` when Render prompts for the `andika-production` group.
3. Confirm `ALLOWED_HOSTS` matches the API's Render hostname. Add any API custom
   domain to this comma-separated list.
4. Configure SMTP values if email delivery is required.
5. Deploy. Render builds `backend/Dockerfile`, runs `alembic upgrade head`,
   starts the API, and checks `/api/v1/health`. It also starts the separate
   notification worker from the same image.
6. Confirm `/api/v1/health`, `/api/v1/health/database`, `/docs`, and
   `/redoc`. The database check reports only connected/unavailable status.

If using a Render plan without a pre-deploy command, do not move migrations into
application startup. Run `alembic upgrade head` once as a deployment step using
the built image and production environment; deploy/start the new web version
only after that command succeeds.

## Vercel

1. Import the repository and set the project Root Directory to `frontend`.
2. Use `npm ci` for install, `npm run build` for build, and `dist` as the output
   directory.
3. Set `VITE_API_BASE_URL` to the full Render API URL including `/api/v1`.
4. Deploy. `frontend/vercel.json` sends browser routes to `index.html` so
   React Router routes survive direct navigation and page refreshes.
5. Add the production frontend origin to Render's `CORS_ORIGINS`. Add exact
   Vercel preview origins only if those deployments need API access; wildcard
   origins are rejected in production.

The frontend keeps access tokens in memory and refresh tokens in an HttpOnly
cookie. Split Vercel/Render hosting requires `SameSite=None; Secure`; cookie
refresh additionally checks the request `Origin` against the configured CORS
allow-list. Do not broaden CORS to `*` to work around a cookie or origin error.

## Troubleshooting

- **Database connection timeout:** verify the Supabase host/port, Render network
  compatibility, pooler username, password URL-encoding, and `sslmode=require`.
- **Migration fails:** read the pre-deploy log, fix or review the migration,
  then redeploy. The API does not silently create the missing schema.
- **Storage upload fails:** check the private bucket name, service-role key,
  bucket upload limit, allowed image MIME types, and Supabase project URL.
- **Browser CORS or refresh failures:** use the exact Vercel origin (scheme and
  domain) in `CORS_ORIGINS`, confirm `VITE_API_BASE_URL` points to Render, and
  keep `REFRESH_COOKIE_SAMESITE=none` for cross-site production hosting.
- **Vercel deep links return 404:** confirm `frontend/vercel.json` is deployed
  and Vercel's Root Directory is `frontend`.
- **Vercel reports `vite: command not found`:** set the project's Root
  Directory to `frontend` so Vercel installs from its lockfile and applies
  `frontend/vercel.json`.
- **Email is not delivered:** configure SMTP for both Render services. The
  notification worker must be running to process queued email.

The current rate limiter is process-local. For deployments with multiple API
instances, add a shared rate-limit backend before relying on limits as a
distributed abuse-control boundary.
