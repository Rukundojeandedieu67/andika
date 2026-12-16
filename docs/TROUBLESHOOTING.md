# Troubleshooting

## API fails at startup

Check `backend/.env`, PostgreSQL reachability, JWT configuration, CORS/allowed hosts, and storage variables. Production validation rejects placeholder secrets, weak database passwords, wildcard hosts/origins, local storage, and public Supabase media.

## Database health is unavailable

Verify `DATABASE_URL`, credentials, SSL/pooler settings, and network access. Run:

```powershell
cd backend
.\.venv\Scripts\alembic.exe current
.\.venv\Scripts\alembic.exe upgrade head
```

Startup does not run migrations.

## Protected routes return 401

Check the `Authorization: Bearer <token>` header. The user and auth session must remain active and unrevoked. Login or refresh again if necessary.

## Cross-origin refresh fails

Verify HTTPS, `REFRESH_COOKIE_SAMESITE=none`, `PUBLIC_APP_URL`, `CORS_ORIGINS`, and exact `ALLOWED_HOSTS`. The cookie must be HttpOnly/Secure and scoped to `/api/v1/auth`.

## CORS or host blocked

Use exact origins without paths or wildcards in production. `CORS_ORIGINS` can be comma-separated or JSON. `ALLOWED_HOSTS` is a comma-separated or JSON host list.

## Email missing

Configure SMTP variables. If SMTP is absent, development writes unsent mail under `backend/var/mail/`; production does not claim delivery.

## Media upload or deletion fails

Confirm author/admin role access, supported JPEG/PNG/WebP content, upload limits, provider credentials, and private Supabase bucket settings. Email verification is not required. An attached image must be detached before deletion.

## Frontend API calls fail

Rebuild after changing `VITE_API_BASE_URL`, and include `/api/v1` in the deployed value. Confirm Vite proxy configuration locally and CORS in production.

## Migration fails

Run `alembic history` and `alembic current`. Back up and repair in staging before production. Do not manually reset migration history or production rows.
