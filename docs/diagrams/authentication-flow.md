# Authentication Flow

```mermaid
sequenceDiagram
    participant Browser
    participant API
    participant DB

    Browser->>API: POST /auth/register
    API->>DB: Create reader and verification state
    API-->>Browser: Public user response

    Browser->>API: POST /auth/login
    API->>DB: Verify user and password
    API->>DB: Create auth session; hash opaque refresh token
    API-->>Browser: Access JWT + HttpOnly refresh cookie

    Browser->>API: Protected request with Bearer access JWT
    API->>DB: Recheck user and live auth session
    API-->>Browser: Authorized response or 401/403

    Browser->>API: POST /auth/refresh with cookie/body token
    API->>DB: Validate and rotate refresh token
    API-->>Browser: New access JWT and refresh cookie

    Browser->>API: POST /auth/logout
    API->>DB: Revoke auth-session family
    API-->>Browser: 204 and cleared cookie
```

Registration cannot create elevated roles. Protected dependencies reject inactive users and revoked or expired auth sessions.
