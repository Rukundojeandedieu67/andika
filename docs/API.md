# API

## Base URLs

- Local API: `http://127.0.0.1:8000/api/v1`
- Interactive OpenAPI: `http://127.0.0.1:8000/docs`
- OpenAPI JSON: `http://127.0.0.1:8000/api/v1/openapi.json`
- ReDoc: `http://127.0.0.1:8000/redoc`

The authoritative route contract is the running FastAPI OpenAPI document. This page summarizes implemented route groups.

## Authentication

Send access tokens as `Authorization: Bearer <access-token>`. Refresh tokens may arrive in the HttpOnly `andika_refresh_token` cookie or in a login-specific request body where a route accepts it. Protected routes return `401` for invalid, expired, inactive, or revoked sessions and `403` for insufficient role or verification.

See [AUTHENTICATION.md](AUTHENTICATION.md).

## Route groups

| Group | Example routes | Access |
|---|---|---|
| Health/system | `GET /health`, `GET /health/database`, `GET /system` | Public |
| Auth | register, login, refresh, logout, password reset, verification | Public except logout |
| Users | `GET/PATCH /users/me` | Authenticated |
| Posts | public article feeds, owner/editorial operations, revisions, views | Mixed |
| Categories/tags | public listings; create/update/admin operations | Public or verified roles |
| Media | upload, metadata, signed variants, administration | Verified author/admin or public for eligible article images |
| Publications | publication management, membership, invitations, editorial queue | Public and member/owner/editor roles |
| Comments | public comments, replies, reports, moderation | Mixed |
| Search/discovery | suggestions, search, authors/publications/articles discovery | Public |
| Notifications | notification list, read state, preferences, delivery stats | Authenticated/admin |
| Analytics | author, publication, platform analytics and CSV exports | Verified author/publication role/admin |
| Chats | conversations and messages | Authenticated participant |
| Moderation | comment reports, moderation status, audit logs | Administrators/article authors as applicable |

## Common examples

Register:

```http
POST /api/v1/auth/register
Content-Type: application/json

{"username":"writer","email":"writer@example.com","password":"example-password-12","full_name":"Example Writer"}
```

Login:

```http
POST /api/v1/auth/login
Content-Type: application/json

{"email":"writer@example.com","password":"example-password-12"}
```

The response contains `access_token`, `token_type`, and token metadata; a refresh cookie is set when the browser accepts it.

Create an article:

```http
POST /api/v1/posts
Authorization: Bearer <access-token>
Content-Type: application/json

{"title":"Example article","excerpt":"A short summary","content":"Article body","allow_comments":true}
```

Upload media:

```http
POST /api/v1/media/upload
Authorization: Bearer <access-token>
Content-Type: multipart/form-data

file=<image>
alt_text=<alternative text>
```

## Pagination

Paginated collections generally accept `page` (default `1`) and `page_size` (default `20`, maximum route-dependent, often `100`). Verify the exact route contract in `/docs`.

## Error envelope

HTTP exceptions use:

```json
{"error":{"code":"not_found","message":"Article not found."}}
```

Validation returns `422`:

```json
{"error":{"code":"validation_error","message":"The request is invalid."},"details":[]}
```

Common codes include `bad_request`, `unauthorized`, `forbidden`, `not_found`, `conflict`, `too_many_requests`, `payload_too_large`, `method_not_allowed`, `service_unavailable`, and `internal_error`. Internal exceptions are logged but never expose SQL or secrets.
