# Development Guide

## Prerequisites

- Docker Engine via Docker Desktop on Windows/macOS; target 29.8.0, validated 29.5.3
- Docker Compose v5+; target 5.5.1, validated 5.1.4
- Git

No local Python or Node.js installation is required — everything runs in Docker containers.

## Quick Start

### 1. Clone the repository
```bash
git clone <repo-url>
cd MedVision
```

### 2. Create environment file
```bash
cp .env.example .env
```

Review `.env` and change passwords if desired (required for production, optional for local dev).

### 3. Start development environment
```bash
docker compose up --build
```

Or in detached mode:
```bash
docker compose up -d --build
```

### 4. Access services
| Service     | URL                           |
|-------------|-------------------------------|
| Frontend    | http://localhost:5173          |
| Backend API | http://localhost:8000          |
| Swagger     | http://localhost:8000/docs     |
| Health      | http://localhost:8000/api/v1/health |
| Readiness   | http://localhost:8000/api/v1/ready  |

### 5. Optional: Database UI (pgAdmin)
```bash
docker compose --profile tools up -d
```
Access at http://localhost:5050 — use credentials from `.env`.

## Stopping Services

```bash
docker compose down
```

> **Warning**: `docker compose down -v` will delete all named volumes including the database!

## Viewing Logs

```bash
docker compose logs -f backend
docker compose logs -f frontend
docker compose logs -f postgres
```

## Hot Reload

### Frontend (Vite HMR)
Edit any file under `frontend/src/` → Vite HMR updates the browser. Polling at 250 ms supports Windows Docker Desktop bind mounts. See SETUP.md for generated-config cleanup and dependency-volume behavior.

### Backend (Uvicorn --reload)
Edit any file under `backend/app/` → Uvicorn automatically restarts the server.

No `docker compose build` required after source changes.

## Database Migrations

Migrations run automatically on backend container startup (`alembic upgrade head`).

To create a new migration (inside backend container):
```bash
docker compose exec backend alembic revision --autogenerate -m "description"
```

To manually run migrations:
```bash
docker compose exec backend alembic upgrade head
```

> **Note**: Auto-migration on startup is a DEV convenience, NOT a production deployment policy.

## Running Tests

### Backend
```bash
docker compose exec backend pytest
docker compose exec backend ruff check .
docker compose exec backend mypy app
```

### Frontend
```bash
docker compose exec frontend npm run build
docker compose exec frontend npm run typecheck
```

## Common Workflows

1. **Add a new backend module**: Create directory under `backend/app/modules/`, add `__init__.py`, register in router.
2. **Add a new frontend feature**: Create directory under `frontend/src/features/`, add components and hooks.
3. **Add a new dependency**: Pin exact version, document the reason, update docs if needed.