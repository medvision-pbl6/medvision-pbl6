# Security Rules

## Secrets Management

1. **Never commit secrets** to Git. The `.env` file is gitignored.
2. `.env.example` contains placeholder values only — never real credentials.
3. Production secrets must be managed via a secure secret manager (e.g., HashiCorp Vault, AWS Secrets Manager), NOT via `.env` files in deployment.
4. All configuration is loaded via environment variables using `pydantic-settings`.

## Authorization

1. **Backend authorization is authoritative.** Every API endpoint must enforce access control.
2. **Frontend role checks are for UX only** — they improve user experience but do NOT constitute security.
3. Apply the **Principle of Least Privilege** — users and services get only the minimum permissions needed.

## Logging & PHI

1. **Never log** passwords, JWT tokens, authorization headers, or secret keys.
2. **Minimize PHI (Protected Health Information) in logs.** Patient names, IDs, clinical data should not appear in application logs.
3. Use structured logging with appropriate log levels.

## CORS

1. CORS origins are **explicitly configured** per environment — never use `allow_origins=["*"]` with credentials.
2. CORS configuration is read from the `CORS_ORIGINS` environment variable.

## Data Sensitivity

1. DICOM files and clinical data are **sensitive medical information**.
2. Storage of clinical files must follow appropriate access controls.
3. Do not store clinical files in Git (`storage/dev/*` is gitignored).

## API Security (Planned)

1. All business endpoints will require authentication (JWT).
2. Rate limiting will be applied to prevent abuse.
3. Input validation via Pydantic models on all endpoints.