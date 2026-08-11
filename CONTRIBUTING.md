# Contributing to SentinelAI

SentinelAI follows the SuperClaude Framework project structure used across
this portfolio. Before making changes, read [`PLANNING.md`](PLANNING.md) for
the architecture (request flow, module responsibilities, phase-gated feature
flags, and key design constraints) and [`TASK.md`](TASK.md) for the current
priority list.

## Development Setup

```bash
# Install dependencies
uv sync

# Run local dev server
uv run uvicorn src.main:app --reload

# Start full stack (Postgres + Redis + API)
docker-compose -f infrastructure/docker-compose.yml up

# Copy env file before first run
cp config/.env.example .env

# Database migrations
uv run alembic upgrade head

# Run all tests
uv run pytest

# Run a single test file
uv run pytest tests/test_main.py -v

# Code quality (all required before committing)
uv run black src tests
uv run isort src tests
uv run flake8 src
uv run mypy src --strict
uv run bandit -r src
```

## Docker

```bash
docker build -f infrastructure/Dockerfile -t sentinelai:latest .
```

## Project Structure

| Path | Purpose |
|---|---|
| `src/main.py` | `create_app()` factory |
| `src/config.py` | `Settings` — env vars, phase feature flags |
| `src/injection_detector.py` | Phase 3 — rule + ML + LLM-judge ensemble |
| `src/pii_detector.py` | Phase 4 — PII detection (flag-gated) |
| `src/policy_engine.py` | Phase 5 — RBAC/ABAC + compliance (flag-gated) |
| `src/model_orchestrator.py` | Phase 6 — cost/quality-aware routing (flag-gated) |
| `src/response_filter.py` | Phase 7 — output filtering (flag-gated) |
| `plugins/` | Reserved extension point — see [`plugins/README.md`](plugins/README.md) |

See [`PLANNING.md`](PLANNING.md) for the authoritative architecture
reference — keep it (and `CLAUDE.md`) in sync with any structural change,
including the `infrastructure/k8s/` documentation/reality gap it tracks.

## Conventions

- Python 3.11+, FastAPI, SQLAlchemy ORM only (no raw SQL), Alembic for all
  schema changes.
- Dependency management is **uv** (`pyproject.toml` + `uv.lock`) — not
  Poetry. Run `uv sync` after pulling changes that touch dependencies.
- All I/O must be `async`; CPU-bound ML work uses `asyncio.to_thread()`.
- Strict mypy — no bare `Any`.
- `structlog` only for logging; never log API keys, passwords, or PII.
- Don't enable a Phase 4–8 feature flag in `config.py` ahead of its phase
  being verified — see `TASK.md`.
- Commit messages follow Conventional Commits, scoped to the project:
  `type(SentinelAI): description` (e.g. `feat(SentinelAI): enable PII detection`).

## License

Proprietary — see [LICENSE](LICENSE). Contributions are accepted under the
same terms as the rest of the repository.
