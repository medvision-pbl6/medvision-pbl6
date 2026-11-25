# Tech Stack

**Frontend:**
- Node.js: 24.21.0 LTS
- TypeScript: 7.0.2
- React: 19.3.0
- React DOM: 19.3.0
- Vite: 8.1.0
- @vitejs/plugin-react: 6.1.1
- MUI (@mui/material): 9.4.0
- @emotion/react: 11.14.0
- @emotion/styled: 11.14.1
- react-router-dom: 7.18.3
- @tanstack/react-query: 5.102.8
- zustand: 5.0.15
- @cornerstonejs/core: 5.8.2

**Backend:**
- Python: 3.13.15
- FastAPI: 0.141.1
- Pydantic: 2.13.5
- pydantic-settings: 2.15.0
- SQLAlchemy: 2.0.52
- Alembic: 1.19.2
- Uvicorn: 0.52.4
- psycopg: 3.3.5
- Celery: 5.6.3
- redis: 8.1.0
- pytest: 9.1.1
- httpx: 0.28.1
- ruff: 0.16.6
- mypy: 2.3.1

**Database:**
- PostgreSQL: target 18.6
- Docker Image: pgvector/pgvector:0.8.6-pg18

**Dev Tools:**
- Redis Server: 8.2.9-bookworm
- pgAdmin 4: 9.17
- Docker Engine target: 29.8.0
- Docker Compose target: 5.5.1

Redis Server baseline correction (approved 2026-09-14): the previous
8.8.2-bookworm image was invalid/unavailable. The corrected baseline is
redis:8.2.9-bookworm. Python redis==8.1.0 and Celery==5.6.3 remain unchanged.
See ADR-0005 for the decision.

**Validated development environment (2026-09-14):**
- Docker Client: 29.5.3
- Docker Server: 29.5.3
- Docker Compose: 5.1.4
- Docker Desktop: 4.78.0, Windows/WSL2 Linux containers
- Actual PostgreSQL: 18.6 (Debian 18.6-1.pgdg12+2); pgvector 0.8.6

All Foundation runtime checks passed on these installed versions. Target versions above remain distinct; version drift alone does not block Foundation.

## MVP additions (Milestone A)
- PyJWT 2.14.0: validated JWT access tokens (https://pypi.org/project/PyJWT/).
- argon2-cffi 25.1.0: Argon2id password hashing (https://pypi.org/project/argon2-cffi/).
Existing locked versions remain unchanged. See ADR-0006.

MVP imaging adds pydicom==3.0.2 for DICOM parsing and metadata validation; no AI inference or replacement imaging framework.

Viewer browser compatibility: events==3.3.0 supplies the Node-compatible EventEmitter required by Cornerstone → xmlbuilder2. Vite aliases events to events/. Upstream: https://github.com/browserify/events. Existing framework versions remain unchanged.

httpx==0.28.1 is now a runtime dependency for external HTTP adapters (same pinned version previously used by tests). Celery and Redis existing dependencies power durable job consumption.

## UI Motion additions
- framer-motion ^14.6.0: cung cấp hệ thống hoạt ảnh cuộn trang (scroll reveal với whileInView), hiệu ứng xuất hiện tuần tự (stagger children) và chuyển cảnh hình ảnh (AnimatePresence) cho Landing Page và các thành phần giao diện bệnh viện số theo yêu cầu nâng cấp trải nghiệm người dùng.

## Frontend QA & Static Analysis devDependencies (System Testing Remediation)
- eslint + @eslint/js + @babel/eslint-parser + @babel/preset-typescript + globals: cung cấp trình phân tích tĩnh ESLint Flat Config tương thích hoàn toàn với `typescript@7.0.2` đã khóa cho script `npm run lint` trong `package.json`.
- vitest + @testing-library/react + @testing-library/dom + @testing-library/jest-dom + jsdom: bộ kiểm thử đơn vị và bất đồng bộ cho logic nghiệp vụ y tế Việt Nam (SĐT, CCCD, BHYT, ngày sinh) và các trạng thái giao diện `Loading` / `Error` / `Retry`.
