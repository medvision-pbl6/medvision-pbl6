# ADR-0003: PostgreSQL with pgvector

**Decision:** Use PostgreSQL 18 with pgvector extension.

**Reasoning:** PostgreSQL is robust and ACID compliant. pgvector allows us to store AI embeddings and perform vector similarity searches in the same database, eliminating the need for a separate vector database.