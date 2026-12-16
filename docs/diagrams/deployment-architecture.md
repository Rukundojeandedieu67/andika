# Deployment Architecture

```mermaid
flowchart TB
    User[Browser]
    Vercel[Vercel: React/Vite build]
    RenderAPI[Render: andika-api web service]
    RenderWorker[Render: andika-notifications worker]
    SupabaseDB[(Supabase PostgreSQL)]
    SupabaseMedia[(Supabase private bucket)]
    SMTP[SMTP provider]

    User --> Vercel
    Vercel -->|HTTPS /api/v1| RenderAPI
    RenderAPI --> SupabaseDB
    RenderAPI --> SupabaseMedia
    RenderAPI -->|persist email jobs| SupabaseDB
    RenderWorker --> SupabaseDB
    RenderWorker --> SMTP
    RenderAPI --> SMTP
```

Render runs database migrations as a pre-deploy step for the web service. Supabase Storage is private, and the API creates signed URLs after authorization. The notification worker shares database and SMTP configuration with the API.
