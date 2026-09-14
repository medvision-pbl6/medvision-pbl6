# Coding Standards

## Python (Backend)

### Type Hints
- Type hints are **mandatory** for all function signatures and class attributes.
- Use modern Python typing syntax (`list[str]`, `str | None` instead of `Optional[str]`).

### Naming
- Variables, functions, modules: `snake_case`
- Classes: `PascalCase`
- Constants: `UPPER_SNAKE_CASE`

### Architecture
- **Service/Repository separation**: Business logic in services, data access in repositories.
- **No circular imports**: Use dependency injection and proper module boundaries.
- **Modular structure**: Each domain module under `app/modules/<name>/` with its own models, schemas, routes.

### Code Quality Tools
- **Ruff**: Linting and formatting (`ruff check .`)
- **mypy**: Static type checking (`mypy app`)
- **pytest**: Testing (`pytest`)

### Import Order
1. Standard library
2. Third-party packages
3. Local application imports

## React / TypeScript (Frontend)

### TypeScript
- **Strict mode is mandatory** (`"strict": true` in tsconfig.json).
- Avoid `any` — use proper types or `unknown`.

### Components
- **Functional components only** — no class components.
- Named exports preferred over default exports.

### State Management
- **Server state**: `@tanstack/react-query` (fetching, caching, synchronizing server data)
- **Global UI/client state**: `zustand` (theme, sidebar state, UI preferences)
- **Do NOT** use Zustand as a substitute for server cache (use TanStack Query).

### Data Fetching
- **Centralize API access** in `src/services/api/` — components do not call `fetch()` directly.
- API base URL comes from environment variable `VITE_API_BASE_URL`.

### File Structure
- **Feature-first organization**: `src/features/<name>/` contains components, hooks, types for that feature.
- Shared components go in `src/components/common/` or `src/components/layout/`.
- Reusable hooks in `src/hooks/`.
- Type definitions in `src/types/`.