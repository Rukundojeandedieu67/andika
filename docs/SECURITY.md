# Security

## Implemented protections

- Passwords use Argon2id.
- Access JWTs are short-lived and signed with HMAC algorithms.
- Refresh, reset, and verification values are opaque and stored as hashes.
- Refresh cookies are HttpOnly and Secure in production.
- Protected routes recheck live auth sessions and account state.
- Production rejects weak or placeholder signing secrets and database passwords.
- Production rejects wildcard CORS/allowed hosts, debug mode, and local storage.
- FastAPI validates requests and suppresses internal exception details.
- Media uploads validate image type, size, dimensions, and generated storage keys.
- EXIF metadata is stripped after orientation processing.
- `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, and `Permissions-Policy` are set.

See [AUTHENTICATION.md](AUTHENTICATION.md), [ENVIRONMENT.md](ENVIRONMENT.md), and [DEPLOYMENT.md](DEPLOYMENT.md).

## Risks and mitigations

| Risk | Current mitigation |
|---|---|
| Refresh-token reuse | Rotate tokens and revoke the session family on reuse |
| Account enumeration | Consistent reset/verification response patterns |
| Password brute force | Authentication and operation-specific rate limits |
| XSS access-token theft | Access tokens remain in memory |
| SQL injection | SQLAlchemy parameterization and Pydantic validation |
| Cross-site cookie abuse | CORS, origin checks, Secure/SameSite cookie settings |
| Media abuse | size, pixel, dimension, type, and key validation |
| Internal leak | stable public error envelope and server-side logs |

## Operational gaps

- Supabase Auth now handles registration, sign-in, refresh, email verification, password recovery, and legacy-account migration after valid legacy credentials. Legacy sessions remain supported during the migration period.
- PostgreSQL RLS policies now cover posts, comments, post tags, redirects, revisions, bookmarks, author follows, and author applications. They use transaction-local verified user identity; a disposable PostgreSQL 16 smoke test verified migration upgrade/downgrade and ownership isolation. The migration has not been applied to the live Supabase project.
- RLS coverage is not yet complete for users, media, reports, analytics, notifications, and other application tables. Keep database access backend-only until those policies, production role grants, and the live Supabase deployment are reviewed and verified.
- Alembic can fall back to `DATABASE_URL` when `MIGRATION_DATABASE_URL` is unset. That fallback requires schema-changing privileges on the API's database role and increases impact if the API is compromised; configure a separate migration role for production isolation. Verify actual PostgreSQL grants and `BYPASSRLS` status during deployment; URL validation cannot prove role attributes.
- The notification worker now has a separate `WORKER_DATABASE_URL`. Provision a dedicated `andika_notification_worker` role with `BYPASSRLS` and only `SELECT`/`UPDATE` on `public.notification_deliveries`; do not share the migration or API credentials.
- Existing accounts need the agreed hybrid migration to Supabase Auth; do not remove legacy authentication until migration and rollback paths are tested.
- No formal vulnerability-disclosure policy or security email is committed.
- No CI dependency/container scanning is visible.
- No committed backup, incident-response, or key-rotation runbook is present.
- WAF/DDoS/alerting depend on hosting configuration.
- Role elevation must be controlled outside public registration.
- Content Security Policy is not currently configured.

## Reporting

Until a security policy is published, report suspected vulnerabilities privately to the repository maintainer through an established private channel. Include reproduction details and impact, while omitting secrets and personal data. Do not test production accounts or disclose findings publicly without authorization.
