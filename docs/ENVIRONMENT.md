# Environment Variables

Configuration comes from `backend/.env` and process environment variables. [`.env.example`](../.env.example) is a project-wide reference; copy the backend and frontend sections into their component files.

## Backend core

| Variable | Default | Purpose |
|---|---|---|
| `ENVIRONMENT` | `development` | `development`, `test`, or `production` |
| `DEBUG` | `false` | SQL logging and debug output; must be false in production |
| `DATABASE_URL` | local PostgreSQL URL | PostgreSQL URL; SQLite allowed only for tests |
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

Supabase variables: `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, `SUPABASE_STORAGE_BUCKET`. The service-role key is server-only. Supabase private delivery is the only supported media delivery mode.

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
