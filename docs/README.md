# MedVision Documentation

- `01-PROJECT-OVERVIEW.md`: High-level vision and scope.
- `02-TECH-STACK.md`: Core tools and locked versions.
- `03-ARCHITECTURE.md`: High-level system architecture.
- `04-DEVELOPMENT-GUIDE.md`: Local setup and commands.
- `05-DOCKER-GUIDE.md`: Docker specific guidelines.
- `06-DATABASE-GUIDELINES.md`: Rules for PostgreSQL/Alembic.
- `07-API-CONVENTIONS.md`: REST API design rules.
- `08-SECURITY-RULES.md`: Security constraints.
- `09-INTEGRATION-CONTRACTS.md`: Interfaces with AI/Hermes.
- `10-CODING-STANDARDS.md`: Python and React standards.
- `11-ROADMAP.md`: Project phases.
- `CHANGELOG.md`: Version history.
- `adr/`: Architecture Decision Records.
- MVP-CHECKLIST.md: active milestone validation.
- database/DOMAIN-MODEL.md, ERD.md, STATE-MACHINES.md: implemented domain.
- ../SETUP.md: reproducible MVP environment and demo flow.

## Real AI handoff

- [AI-MODEL-AUDIT.md](AI-MODEL-AUDIT.md): checkpoint, exact labels, preprocessing and thresholds.
- [REAL-AI-INTEGRATION.md](REAL-AI-INTEGRATION.md): setup, API, persistence, failure handling and viewer transform.
- [AI-INFERENCE-BENCHMARK.md](AI-INFERENCE-BENCHMARK.md): measured CPU/CUDA performance and equivalence.
- [AI-QUALITY-GATE.md](AI-QUALITY-GATE.md): reported model metrics and clinical evidence limits.
- [REAL-HERMES-INTEGRATION.md](REAL-HERMES-INTEGRATION.md): real persisted AI input to explicitly mock Hermes.
- [HERMES-E2-SYNTHETIC-WEB-DEMO.md](HERMES-E2-SYNTHETIC-WEB-DEMO.md): opt-in two-turn Hermes workup for one synthetic E2 study in the doctor page.
- [HERMES-CLINICAL-WORKUP-HANDOFF.md](HERMES-CLINICAL-WORKUP-HANDOFF.md): gated doctor-approved orders, LAB/IMAGING routing and application-confirmed result readiness.
- [hermes/](hermes/README.md): tập hợp toàn bộ 10 báo cáo theo trình tự thời gian về quá trình phát triển và kết quả của phân hệ Hermes (từ Phase 01 đến Phase 07).
- [ADR-0008](adr/ADR-0008-REAL-AI-PROVENANCE-AND-HEATMAPS.md): integration decisions.
- verification/real-ai/: machine-readable engineering evidence, synthetic test identifiers only.

## Hospital workflow documentation

- [Hospital workflow](HOSPITAL-WORKFLOW.md)
- [Gap analysis](HOSPITAL-WORKFLOW-GAP.md)
- [Queue design](QUEUE-DESIGN.md)
- [Encounter state machine](ENCOUNTER-STATE-MACHINE.md)
- [Role permissions v2](ROLE-PERMISSIONS-V2.md)
- [Hospital workflow V2 plan](HOSPITAL-WORKFLOW-V2-PLAN.md)
- [Hospital workflow V2 implementation prompt](HOSPITAL-WORKFLOW-V2-PROMPT.md)
- [Hospital Workflow V2 manual testing](HOSPITAL-WORKFLOW-V2-MANUAL-TEST.md)
- [Hospital Workflow V2 verification report](HOSPITAL-WORKFLOW-V2-TEST-REPORT.md)
- [Public content management](PUBLIC-CONTENT-MANAGEMENT.md)
- [Identity and account-recovery safeguards](IDENTITY-ACCESS-SAFETY.md)
- [LAN QR patient login](LAN-QR-PATIENT-LOGIN.md)
- [Hospital workflow audit — 2026-10-20](HOSPITAL-WORKFLOW-AUDIT-2026-10.md)
- [Post-audit hardening progress — 2026-10-20](POST-AUDIT-HARDENING-2026-10.md)
- [Web development roadmap — 2026-10](WEB-DEVELOPMENT-ROADMAP-2026-10.md)
- [Frontend UI/UX, A11y & SEO standardization report — 2026-11-24](FRONTEND-UI-UX-STANDARDIZATION-2026-11.md)
- [Online appointment architecture design](ONLINE-APPOINTMENT-DESIGN.md)
- [Agent skills 2-zone architecture (`skillfe` & `skilltester`) — 2026-11-25](AGENT-SKILLS-ARCHITECTURE-2026-11.md)
- [System testing & healthcare security audit — 2026-11-25](SYSTEM-TESTING-SECURITY-AUDIT-2026-11.md)
- [Post-audit TDD remediation, Hermes PR #8 sync & QA verification — 2026-11-25](POST-AUDIT-TDD-REMEDIATION-2026-11.md)
- [Deep verification Round 2: adversarial RBAC/IDOR, concurrency torture & multi-role live E2E — 2026-11-25](DEEP-VERIFICATION-ROUND2-2026-11.md)
