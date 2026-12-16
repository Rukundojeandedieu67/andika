# Local Development

## Prerequisites

- Python 3.11
- PostgreSQL
- Node.js and npm
- PowerShell or a compatible shell

## Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\alembic.exe upgrade head
.\.venv\Scripts\uvicorn.exe app.main:app --reload --host 127.0.0.1 --port 8000
```

Create a PostgreSQL database and set `DATABASE_URL`. Open `/docs`, `/api/v1/health`, and `/api/v1/health/database`.

Optional worker:

```powershell
.\.venv\Scripts\python.exe -m app.workers.notification_worker
```

## Frontend

```powershell
cd frontend
npm install
Copy-Item .env.example .env
npm run dev
```

Open `http://localhost:5173`. Vite proxies `/api` to `127.0.0.1:8000`.

## Commands

| Area | Command | Purpose |
|---|---|---|
| Backend | `pytest` | Backend tests |
| Backend | `ruff check app tests` | Python lint |
| Backend | `alembic upgrade head` | Apply migrations |
| Frontend | `npm run dev` | Development server |
| Frontend | `npm run build` | TypeScript/Vite build |
| Frontend | `npm run lint` | ESLint |
| Frontend | `npm run test` | Vitest |
| Frontend | `npm run preview` | Preview built output |

## Conventions

Keep HTTP concerns in endpoints, domain rules in services, persistence in repositories/models, and contracts in Pydantic schemas. Add migrations for schema changes. Do not accept author or elevated-role identity from public payloads. Keep secrets out of source and logs.

See [TESTING.md](TESTING.md), [CONTRIBUTING.md](CONTRIBUTING.md), and [ENVIRONMENT.md](ENVIRONMENT.md).
