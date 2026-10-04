# Docker Guide

## Commands Reference

### Start services (with build)
```bash
docker compose up --build
```

### Start in background
```bash
docker compose up -d
```

### View logs
```bash
docker compose logs -f backend
docker compose logs -f frontend
docker compose logs -f postgres
docker compose logs -f redis
```

### Stop services
```bash
docker compose down
```

### Start with pgAdmin (dev tools)
```bash
docker compose --profile tools up -d
```

### View running containers
```bash
docker compose ps
```

### Rebuild a specific service
```bash
docker compose build backend
docker compose build frontend
```

### Execute command inside a container
```bash
docker compose exec backend bash
docker compose exec frontend sh
docker compose exec postgres psql -U medvision -d medvision
```

## Important Warnings

> **⚠️ DANGER**: Running `docker compose down -v` will permanently delete all named Docker volumes, including:
> - `postgres_data` (your development database)
> - `redis_data` (cached data)
> - `frontend_node_modules`
> - `pgadmin_data`
>
> Only use this when you intentionally want a clean reset.

## Services Overview

| Service   | Image                           | Port  | Healthcheck     |
|-----------|---------------------------------|-------|-----------------|
| postgres  | pgvector/pgvector:0.8.6-pg18    | 5432 (internal) | pg_isready |
| redis     | redis:8.2.9-bookworm            | 6379 (internal) | redis-cli ping |
| backend   | python:3.13.15-slim (custom)    | 8000  | —               |
| frontend  | node:24.21.0-bookworm-slim (custom) | 5173 | —            |
| pgadmin   | dpage/pgadmin4:9.17             | 5050  | — (tools only)  |

## Volumes

| Volume                  | Purpose                     |
|-------------------------|-----------------------------|
| postgres_data           | PostgreSQL data persistence |
| redis_data              | Redis data persistence      |
| frontend_node_modules   | npm dependencies cache      |
| pgadmin_data            | pgAdmin settings            |

## Network

All services are on `medvision_network` (bridge driver). Services communicate using their service names as hostnames (e.g., `postgres`, `redis`). PostgreSQL and Redis are not published to the host; use `docker compose exec` for direct CLI access. pgAdmin remains available only at `localhost:5050` when its tools profile is started.

## pgAdmin Connection

When connecting pgAdmin to PostgreSQL:
- **Host**: `postgres` (Docker service name)
- **Port**: `5432`
- **Database**: value of `POSTGRES_DB` in `.env`
- **User/Password**: values of `POSTGRES_USER`/`POSTGRES_PASSWORD` in `.env`

## Foundation corrections and validated runtime (2026-09-14)

- Previous Redis Server 8.8.2-bookworm was invalid/unavailable. Approved baseline: redis:8.2.9-bookworm; Python redis 8.1.0 and Celery 5.6.3 unchanged (ADR-0005).
- PostgreSQL 18 mounts postgres_data at /var/lib/postgresql, not the legacy /var/lib/postgresql/data path.
- pgAdmin stays at 9.17. Use admin@example.com as the sample bootstrap email; admin@medvision.local is rejected as a reserved domain. No volume reset was needed.
- Validated: Docker Client/Server 29.5.3, Compose 5.1.4, Desktop 4.78.0. Target versions are documented separately.
- Vite uses polling on bind mounts; Uvicorn uses --reload. Both were tested by editing and restoring source without rebuilding.
- Plain docker compose down excludes the optional pgAdmin profile, so its container may keep the network in use. Core services were recreated successfully and PostgreSQL persistence passed. To stop pgAdmin too, use docker compose --profile tools down (without -v).
