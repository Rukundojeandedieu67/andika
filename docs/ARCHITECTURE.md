# Architecture

## Components

- **Frontend:** React 19, React Router, TanStack Query, Axios, Zod, and Vite in `frontend/`.
- **API:** FastAPI in `backend/app/`, grouped by versioned routers under `/api/v1`.
- **Database:** PostgreSQL through SQLAlchemy 2.1 and Alembic.
- **Storage:** local filesystem, S3-compatible storage, or Supabase Storage through a common storage interface.
- **Worker:** `app.workers.notification_worker` processes queued notification email deliveries.
- **Mail:** SMTP delivery through a server-side email service; unsent mail is stored locally only in development.

See [system architecture](diagrams/system-architecture.md).

## Request flow

1. Vite serves the React application locally or Vercel serves the production build.
2. Axios calls `/api/v1`; Vite proxies `/api` locally and Vercel rewrites SPA paths.
3. FastAPI applies Trusted Host and CORS middleware, resolves request dependencies, and dispatches a versioned route.
4. Endpoints delegate to services. Services enforce permissions and call repositories or SQLAlchemy models.
5. SQLAlchemy reads or writes PostgreSQL. Storage providers store media separately.
6. Services return Pydantic response models; FastAPI emits the stable error envelope.

## Backend boundaries

- `api/v1/endpoints`: transport, parameters, response models, and HTTP status.
- `services`: domain rules, authorization checks, transactions, and orchestration.
- `repositories`: focused persistence queries.
- `models`: SQLAlchemy tables and relationships.
- `schemas`: Pydantic request/response contracts.
- `core`: settings, security, cookies, dependencies, and rate limiting.
- `infrastructure/storage`: local, S3, and Supabase implementations.

Startup does not create or migrate tables. The [database guide](DATABASE.md) explains Alembic usage.

## Authentication

The browser receives a short-lived JWT access token and an opaque refresh-token cookie. Access tokens identify the user and live auth session; protected dependencies recheck the session and account state against PostgreSQL. Refresh tokens are hashed at rest and rotated. See [AUTHENTICATION.md](AUTHENTICATION.md) and [the authentication diagram](diagrams/authentication-flow.md).

## Media

Media uploads are processed by Pillow, de-EXIFed, and persisted as original, large, medium, and thumbnail variants. In production the configured provider must be durable; local storage is rejected by production validation. Private delivery creates signed URLs. Public Supabase delivery is intentionally rejected by configuration.

## Data and communications

PostgreSQL stores account, article, publication, comment, media metadata, notification, search, analytics, and chat state. Notification deliveries are persisted as jobs and handled separately by the worker. The API and worker share configuration and database access but have distinct processes.

## Design decisions

- Public registration creates only `reader` accounts. Elevated roles are assigned out of band.
- Public routes expose only published, visible content.
- Article deletion is soft deletion. Category/tag deletion and media deletion have explicit relationship rules.
- The frontend keeps access tokens in memory and never stores refresh tokens in browser storage.
- Migrations are the source of schema truth; startup does not mutate the schema.
- Production configuration fails fast for weak secrets, wildcard origins, local storage, and invalid database settings.
