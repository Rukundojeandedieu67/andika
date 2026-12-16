# System Architecture

```mermaid
flowchart LR
    Browser[React 19 / Vite] -->|HTTPS /api/v1| API[FastAPI API]
    API --> Auth[Security and dependencies]
    API --> Services[Domain services]
    Services --> Repositories[Repositories]
    Repositories --> DB[(PostgreSQL)]
    Services --> Storage{Storage provider}
    Storage -->|Development| Local[Local filesystem]
    Storage -->|Optional| S3[S3-compatible object storage]
    Storage -->|Production| Supabase[Supabase Storage]
    API --> Mail[SMTP service]
    Worker[Notification worker] --> DB
    Worker --> Mail
```

The frontend may use Vite locally or Vercel in production. FastAPI routes delegate domain behavior to services and repositories. Database schema changes are applied through Alembic, not application startup.
