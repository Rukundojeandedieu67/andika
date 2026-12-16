# Authentication and Authorization

## Account lifecycle

Registration requires a valid email, username, and password. It creates a reader account and sends an optional verification message when SMTP is configured. Email verification is not required to use account features. Public registration cannot create author or administrator accounts.

Passwords:

- minimum 12 characters and maximum 1024;
- contain at least one letter and one digit;
- cannot be a common password;
- cannot contain the username or email local part;
- cannot have surrounding whitespace;
- are stored as Argon2id hashes.

Email verification, password reset, and refresh tokens use high-entropy opaque values in JSON or URL fragments. The database stores SHA-256 hashes for opaque tokens rather than raw values.

See [the authentication flow diagram](diagrams/authentication-flow.md).

## Access tokens

Access JWTs use the configured `JWT_ALGORITHM` (default HS256) and expire after `ACCESS_TOKEN_EXPIRE_MINUTES` (default 15). Claims include `sub`, `sid`, `type`, `iat`, and `exp`. Every protected request reloads the user and auth session and rejects revoked or expired sessions.

Send the access token in `Authorization: Bearer <token>`. Do not place it in URLs or refresh cookies.

## Refresh sessions

The refresh token is an opaque, high-entropy value stored as a hash. The browser stores it in `andika_refresh_token`, an HttpOnly cookie scoped to `/api/v1/auth`. It is Secure in production and SameSite is strict locally or none across the Vercel/Render origin boundary. Token lifetime is `REFRESH_TOKEN_EXPIRE_DAYS`.

Refresh rotates the token. Presenting an already-used refresh token revokes the session family. Logout revokes the caller's family and clears the cookie.

The API may accept refresh tokens in an optional JSON body for non-browser clients. Browser cookie origin/CSRF checks apply to cookie refresh and only configured CORS origins are allowed.

## Email links

Reset and verification tokens are placed in the URL fragment (`#token=...`). The fragment is not normally sent to the server as request path or headers. Development mail delivery:

- is not delivered without SMTP configuration;
- writes local mail under `backend/var/mail/`;
- is reported as unavailable rather than falsely reported as sent.

## Authorization roles

| Role | Capabilities |
|---|---|
| Reader | comment and consume public content; view account; participate in chats/publications if membership permits |
| Author | authors can draft articles, upload media, create tags, and manage owned content |
| Administrator | administrators can administer articles, taxonomy, media, comments/reports, analytics, notifications, and platform content |

Public registration cannot select or elevate a role. Email verification is optional and does not gate role capabilities.

## Protected route rules

FastAPI dependencies distinguish:

- `CurrentUser`: valid access token and live auth session;
- `ActiveUser`: active account;
- `VerifiedUser`: active account; the legacy dependency name does not require email verification;
- `AuthorUser`: author or administrator;
- `AdminUser`: administrator.

Publication roles and article ownership are additionally checked in publication/editorial services.
