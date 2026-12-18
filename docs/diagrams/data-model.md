# Data Model

```mermaid
erDiagram
    USERS ||--o{ AUTH_SESSIONS : owns
    USERS ||--o{ PASSWORD_RESET_TOKENS : has
    USERS ||--o{ EMAIL_VERIFICATION_TOKENS : has
    USERS ||--o{ POSTS : authors
    USERS ||--o{ POST_BOOKMARKS : saves
    USERS ||--o{ AUTHOR_FOLLOWS : follows
    USERS ||--o{ AUTHOR_FOLLOWS : followed_by
    USERS ||--o{ AUTHOR_APPLICATIONS : requests
    USERS ||--o{ COMMENTS : writes
    USERS ||--o{ MEDIA : uploads
    USERS ||--o{ COMMENT_REPORTS : submits
    USERS ||--o{ NOTIFICATIONS : receives

    PUBLICATIONS ||--o{ PUBLICATION_MEMBERSHIPS : has
    PUBLICATIONS ||--o{ PUBLICATION_INVITATIONS : has
    PUBLICATIONS ||--o{ PUBLICATION_AUDIT_LOGS : records
    PUBLICATIONS ||--o{ POSTS : contains
    USERS ||--o{ PUBLICATION_MEMBERSHIPS : joins

    POSTS ||--o{ POST_REVISIONS : has
    POSTS ||--o{ POST_REDIRECTS : keeps
    POSTS ||--o{ COMMENTS : receives
    POSTS ||--o{ POST_BOOKMARKS : saved_as
    POSTS }o--o{ CATEGORIES : classified_as
    POSTS }o--o{ TAGS : tagged_with
    POSTS ||--o{ ARTICLE_VIEWS : records
    POSTS ||--o{ EDITORIAL_EVENTS : tracks

    COMMENTS ||--o{ COMMENT_REPORTS : receives
    MEDIA ||--o{ MEDIA_VARIANTS : produces
    POSTS }o--|| MEDIA : featured_image

    NOTIFICATIONS ||--o{ NOTIFICATION_DELIVERIES : queues
    USERS ||--|| NOTIFICATION_PREFERENCES : configures

    CONVERSATIONS ||--o{ CHAT_MESSAGES : contains
    USERS ||--o{ CONVERSATIONS : participates
```

This diagram shows principal domain relationships. Authoritative constraints and indexes are in SQLAlchemy models and Alembic migrations.
