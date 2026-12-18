# API

## Base URLs

- Local API: `http://127.0.0.1:8000/api/v1`
- Interactive OpenAPI: `http://127.0.0.1:8000/docs`
- OpenAPI JSON: `http://127.0.0.1:8000/api/v1/openapi.json`
- ReDoc: `http://127.0.0.1:8000/redoc`

The authoritative route contract is the running FastAPI OpenAPI document. This page summarizes implemented route groups.

## Authentication

Send access tokens as `Authorization: Bearer <access-token>`. Refresh tokens may arrive in the HttpOnly `andika_refresh_token` cookie or in a login-specific request body where a route accepts it. Protected routes return `401` for invalid, expired, inactive, or revoked sessions and `403` for insufficient role.

See [AUTHENTICATION.md](AUTHENTICATION.md).

## Route groups

| Group | Example routes | Access |
|---|---|---|
| Health/system | `GET /health`, `GET /health/database`, `GET /system` | Public |
| Auth | register, login, refresh, logout, password reset, optional email verification | Public except logout |
| Users | `GET/PATCH /users/me` | Authenticated |
| Posts | public article feeds, permission-checked owner/editorial operations, revisions, views, reactions, reports | Mixed |
| Categories/tags | public listings; create/update/admin operations | Public or role-restricted |
| Media | upload, metadata, signed variants, administration | `posts.create` for uploads; owners/admins for private management; public for eligible article images |
| Publications | publication management, membership, invitations, editorial queue | Public and member/owner/editor roles |
| Comments | public comments, replies, reports, moderation | Mixed |
| Search/discovery | suggestions, search, authors/publications/articles discovery | Public |
| Notifications | notification list, read state, preferences, delivery stats | Authenticated/admin |
| Reader | private bookmarks, author follows, following feed | Authenticated |
| Author applications | submit and track a request; administrator review | Authenticated reader/admin |
| Analytics | author, publication, platform analytics and CSV exports | Author/publication role/admin |
| Chats | conversations and messages | Authenticated participant |
| Moderation | post/comment reports, permission-checked moderation status, audit logs | Moderators and users with delegated permissions |
| Access control | effective permission reads, user role/permission management, audit history | Authenticated user for own permissions; super administrator for management |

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

Post engagement and moderation:

```http
GET /api/v1/posts/{post_id}/engagement
POST /api/v1/posts/{post_id}/like
DELETE /api/v1/posts/{post_id}/like
POST /api/v1/posts/{post_id}/report

GET /api/v1/moderation/post-reports?status=open
PATCH /api/v1/moderation/post-reports/{report_id}
PATCH /api/v1/moderation/posts/{post_id}/status
GET /api/v1/moderation/post-logs
```

Engagement counts are public; like and report writes require authentication. A
user can report a post only once. Reporting never changes post visibility.
Administrators can resolve or dismiss reports separately from hiding or
restoring a published post. Hide and restore decisions are recorded in the
post moderation history. Hidden posts are excluded from public reads and feeds,
but remain available to their authors and users authorized to manage posts.

Reader features:

```http
GET /api/v1/reader/bookmarks?page=1&page_size=20
GET /api/v1/reader/bookmarks/{post_id}/status
POST /api/v1/reader/bookmarks/{post_id}
DELETE /api/v1/reader/bookmarks/{post_id}
GET /api/v1/reader/following/{author_id}
PUT /api/v1/reader/following/{author_id}
DELETE /api/v1/reader/following/{author_id}
GET /api/v1/reader/following-feed?page=1&page_size=20

POST /api/v1/author-applications
GET /api/v1/author-applications/mine
GET /api/v1/author-applications?status=pending
PATCH /api/v1/author-applications/{application_id}/review
```

Bookmarks and follows belong to the authenticated user. Bookmark and feed
results include only publicly listed articles. Author applications are
reviewed by administrators and recorded in the access-control audit history.
An approval does not change a user's role: only a super administrator can
assign the Author role, preserving the existing role-management boundary.

Content permissions and delegation:

```http
GET /api/v1/access-control/me
GET /api/v1/access-control/users?page=1&page_size=25&search=writer
GET /api/v1/access-control/users/{user_id}/permissions
PATCH /api/v1/access-control/users/{user_id}/permissions
PATCH /api/v1/access-control/users/{user_id}/role
GET /api/v1/access-control/audit
```

The self endpoint returns the caller's effective content permission keys and
the subset usable for platform-wide moderation.
Only the configured super administrator can manage other users' roles and
content permission overrides. Moderator and administrator access to content
operations is checked by the corresponding permission at the API boundary.
Permission and role changes are retained in the access-control audit history.
Author-application decisions are also retained in that audit history. Apply
Alembic migrations through revision `b6e4a3c1907f` before deploying the
backend or frontend changes.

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
