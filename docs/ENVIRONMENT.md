# Environment Variables

Configuration comes from `backend/.env` and process environment variables. [`.env.example`](../.env.example) is a project-wide reference; copy the backend and frontend sections into their component files.

## Backend core

| Variable | Default | Purpose |
|---|---|---|
| `ENVIRONMENT` | `development` | `development`, `test`, or `production` |
| `DEBUG` | `false` | SQL logging and debug output; must be false in production |
| `AUTH_PROVIDER` | `legacy` | `legacy` or `supabase_hybrid`; production uses Supabase Auth with next-sign-in migration for legacy users |
| `DATABASE_URL` | local PostgreSQL URL | Runtime PostgreSQL URL; Alembic also uses it when `MIGRATION_DATABASE_URL` is unset, so it then needs DDL privileges |
| `MIGRATION_DATABASE_URL` | unset | Optional separate PostgreSQL migration role used by Alembic when set |
| `JWT_SECRET_KEY` | development placeholder | HMAC signing secret; 32+ chars in production |
| `JWT_ALGORITHM` | `HS256` | HS256, HS384, or HS512 |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `15` | 1–60 |
| `REFRESH_TOKEN_EXPIRE_DAYS` | `7` | 1–30 |
| `PUBLIC_APP_URL` | local Vite origin | absolute origin used in email links |
| `REFRESH_COOKIE_SAMESITE` | `strict` | strict, lax, or none |
| `CORS_ORIGINS` | local Vite origins | comma list or JSON list |
| `ALLOWED_HOSTS` | `*` locally | comma list or JSON list |

## Optional initial administrator

The application can create or promote the initial administrator on startup:

| Variable | Purpose |
|---|---|
| `BOOTSTRAP_SUPER_ADMIN` | default `false`; enable only for initial setup |
| `SUPER_ADMIN_EMAIL` | required when bootstrap is enabled |
| `SUPER_ADMIN_USERNAME` | required when bootstrap is enabled |
| `SUPER_ADMIN_FULL_NAME` | optional display name |
| `SUPER_ADMIN_PASSWORD` | 12–1024 characters; remove after bootstrap |

Startup ensures the account and logs only the exception type if bootstrap fails. Disable bootstrap and remove `SUPER_ADMIN_PASSWORD` immediately after setup.

## Mail

Set `SMTP_HOST` and `SMTP_FROM_EMAIL` to enable mail. `SMTP_USERNAME`, `SMTP_PASSWORD`, `SMTP_PORT`, and `SMTP_USE_TLS` control delivery. If mail is not configured, the API intentionally reports unavailable delivery and development writes unsent mail locally.

## Storage

`STORAGE_PROVIDER` is `local`, `s3`, or `supabase`. Local storage uses `MEDIA_STORAGE_DIR`, defaulting to `backend/var/media`. Production rejects local storage.

S3 variables: `S3_BUCKET`, `S3_REGION`, `S3_ENDPOINT_URL`, `S3_ACCESS_KEY_ID`, `S3_SECRET_ACCESS_KEY`, `S3_PUBLIC_BASE_URL`.

Supabase Auth uses `SUPABASE_URL`, `SUPABASE_ANON_KEY`, and `SUPABASE_SERVICE_ROLE_KEY`. The anon key is public configuration; the service-role key is server-only and used only by backend Auth administration. Supabase Storage additionally uses `SUPABASE_STORAGE_BUCKET`; private delivery is the only supported media delivery mode.

Add `${PUBLIC_APP_URL}/verify-email` and `${PUBLIC_APP_URL}/reset-password` to the Supabase Auth redirect allowlist. Supabase Auth sends confirmation and password-recovery links to these frontend routes.

Alembic uses `MIGRATION_DATABASE_URL` when set; otherwise it falls back to `DATABASE_URL` and logs a warning. In fallback mode, the API's database role must be able to apply schema changes, which grants the running API more privilege. Prefer a separate migration role for production isolation. The notification worker uses `WORKER_DATABASE_URL` and a dedicated `andika_notification_worker` login with `BYPASSRLS`, granted only `SELECT` and `UPDATE` on `public.notification_deliveries`; do not give that role general schema or table access. Set it only in the worker's environment group.

Provision the login before the first migration. After Alembic creates `notification_deliveries`, grant only the needed table access. Replace the password locally and never commit it:

```sql
CREATE ROLE andika_notification_worker LOGIN PASSWORD '<generated-secret>' BYPASSRLS;
GRANT CONNECT ON DATABASE postgres TO andika_notification_worker;
GRANT USAGE ON SCHEMA public TO andika_notification_worker;

-- Run after the initial Alembic migration creates the outbox table.
GRANT SELECT, UPDATE ON TABLE public.notification_deliveries TO andika_notification_worker;
```

The worker's separate Render environment group should contain `PROCESS_ROLE=notification_worker`, `WORKER_DATABASE_URL`, and only the SMTP settings it needs. It must not receive the migration URL, API runtime URL, JWT secret, or Supabase service-role key.

PostgreSQL RLS policies are not yet complete; see [SECURITY.md](SECURITY.md) before enabling production traffic.

Media limits include `MEDIA_MAX_UPLOAD_BYTES`, `MEDIA_MAX_PIXELS`, `MEDIA_MAX_DIMENSION`, `MEDIA_LARGE_EDGE`, `MEDIA_MEDIUM_EDGE`, `MEDIA_THUMBNAIL_EDGE`, `MEDIA_WEBP_QUALITY`, `MEDIA_DELIVERY`, and `MEDIA_SIGNED_URL_SECONDS`.

## Domain limits

The remaining variables control password reset and verification lifetimes, comment/report/invitation/view/suggestion limits, notification polling/batch/attempt limits, and the verification resend cooldown. Their names and defaults are listed in [backend/.env.example](../backend/.env.example).

## Frontend

`frontend/.env` should use:

```dotenv
VITE_API_BASE_URL=/api/v1
```

For Vercel, set `VITE_API_BASE_URL=https://andika-api.onrender.com/api/v1`. Vite variables are public and must never contain secrets.

## Secret management

- Do not commit `.env`, private keys, SMTP passwords, service-role keys, or S3 secrets.
- Use Render environment groups and Vercel project environment variables for production.
- Use a random JWT secret of at least 32 characters.
- Rotate exposed secrets, invalidate sessions if signing keys change, and update CORS/allowed-host values together.
