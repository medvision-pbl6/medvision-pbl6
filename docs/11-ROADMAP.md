# Project Roadmap

Current development MVP milestones A–G are verified; see MVP-CHECKLIST.md and verification/MVP-HANDOFF.md. The phase outline below is historical planning. Advanced features, live-service validation and production deployment are separate follow-up work.

## Phase 01: Foundation ✅ *(Completed foundation)*
- Project skeleton and directory structure
- Docker development environment (PostgreSQL, Redis, Backend, Frontend)
- FastAPI backend with health/readiness endpoints
- React frontend with status page
- Alembic migration infrastructure with pgvector
- Documentation foundation
- AGENTS.md for AI coding agents

## Phase 02: Database Design
- Business ERD (Patient, Study, User, etc.)
- Alembic migrations for domain tables
- Seed data for development

## Phase 03: Backend Core
- Authentication (JWT)
- RBAC (Role-Based Access Control)
- User management
- Core API endpoints
- Service/Repository layer implementation

## Phase 04: Frontend Core
- Authentication UI
- Navigation and layout
- Dashboard
- Core UI components

## Phase 05: DICOM
- DICOM upload and storage
- DICOM metadata parsing
- Cornerstone.js viewer integration
- Study-image association

## Phase 06: AI Integration
- AI Service client implementation
- AI result storage and display
- AI status tracking

## Phase 07: Hermes Integration
- Hermes client implementation
- Clinical reasoning display
- Draft report from Hermes

## Phase 08: Doctor Review
- Review workflow
- Doctor annotations
- Approval/rejection flow

## Phase 09: Report / Audit / Admin
- Final report generation
- Report sign-off and release
- Audit trail
- Admin dashboard

## Phase 10: Integration Testing
- End-to-end testing
- Performance testing
- Security audit
- Deployment preparation