# ADR-0006: MVP authentication and domain integrity

Accepted for the 2026-09-14 master MVP request; modular monolith and locked stack retained.

- JWT access tokens use PyJWT 2.14.0 (algorithm allowlist, issuer/audience/expiry).
- Argon2id hashing uses argon2-cffi 25.1.0. Both are new focused dependencies,
  not replacement frameworks. Sources: https://pypi.org/project/PyJWT/ and
  https://pypi.org/project/argon2-cffi/.
- Opaque refresh tokens are stored only as SHA-256 digests; HttpOnly SameSite=Strict
  cookies, rotation, replay revocation and database session checks support logout.
  Browser origins are required on auth mutations. Production requires secure cookies
  and a generated signing secret; development seed never runs automatically.
- RBAC grants live in relational tables; patient ownership is enforced independently.
- Immutable integration outputs, audit/event logs and signed report content are
  enforced with PostgreSQL triggers; new Alembic migrations preserve history.
- SQL parameter echo is disabled to avoid logging PHI.
