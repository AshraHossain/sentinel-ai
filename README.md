# SentinelAI

Enterprise AI Security & Governance Platform — a FastAPI gateway that intercepts, inspects, and governs all LLM requests before they reach the model.

## What It Does

Every AI request passes through a multi-layer security pipeline:

```
Client → Auth → Rate Limit → Token Count
       → Injection Detection (Phase 3)
       → PII Detection (Phase 4)
       → Policy Engine / RBAC / ABAC (Phase 5)
       → Model Orchestrator (Phase 6)
       → Response Filter (Phase 7)
       → Audit Log → LLM
```

## Quick Start

```bash
# Copy env file
cp config/.env.example .env

# Start full stack (Postgres + Redis + API)
docker-compose -f infrastructure/docker-compose.yml up

# Run database migrations
alembic upgrade head

# API is available at http://localhost:8000
# Interactive docs at http://localhost:8000/api/docs
```

## Framework

SentinelAI follows the SuperClaude Framework project structure:

- [`PLANNING.md`](PLANNING.md) — architecture, module responsibilities, and design constraints (source of truth, kept in sync with `CLAUDE.md`)
- [`TASK.md`](TASK.md) — priority-ordered task list
- [`plugins/`](plugins/README.md) — reserved extension point for a real Kubernetes deployment plugin and the LLM-as-judge Anthropic integration
- [`CONTRIBUTING.md`](CONTRIBUTING.md) — development setup and contribution workflow

## Getting Started

```bash
# Install dependencies
uv sync

# Run local dev server
uv run uvicorn src.main:app --reload
```

## Development Setup

```bash
# Install dependencies
uv sync

# Run local dev server
uv run uvicorn src.main:app --reload

# Run tests
uv run pytest

# Run a single test file
uv run pytest tests/test_main.py -v

# Code quality (all required before committing)
uv run black src tests
uv run isort src tests
uv run flake8 src
uv run mypy src
uv run bandit -r src
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/health` | Service liveness check |
| `GET` | `/api/v1/health` | Detailed component health |
| `GET` | `/api/v1/config` | Active feature flags |
| `POST` | `/api/v1/users` | Create user (admin) |
| `POST` | `/api/v1/api-keys` | Issue an API key |
| `GET` | `/api/v1/api-keys` | List API keys |
| `POST` | `/api/v1/requests` | **Main gateway — submit an AI request** |
| `GET` | `/api/v1/metrics` | Aggregate metrics |
| `GET` | `/api/v1/audit-logs` | Paginated audit trail |
| `POST` | `/api/v1/test-injection` | Dev-only: test detection on a prompt |

All authenticated endpoints require `Authorization: Bearer <api_key>`.

## Phase Roadmap

| Phase | Status | Feature |
|-------|--------|---------|
| 1 | Done | FastAPI foundation, auth, structured logging |
| 2 | Done | Rate limiting (Redis), token counting (tiktoken) |
| 3 | **Active** | Injection detection — rule-based + ML ensemble |
| 4 | Pending | PII detection via Microsoft Presidio |
| 5 | Pending | Policy engine — RBAC/ABAC, HIPAA/PCI/GDPR |
| 6 | Pending | Model orchestrator — cost/quality-aware routing |
| 7 | Pending | Response filtering |
| 8 | Pending | RAG pipeline security |
| 9 | Pending | Kubernetes HA, HPA, observability |

## Injection Detection (Phase 3)

Three-stage ensemble in `src/injection_detector.py`:

1. **Rule-based** — 7 YARA-like pattern categories (direct injection, jailbreak, token smuggling, encoding evasion, code exec, system prompt leak, context switching). Blocks CRITICAL immediately.
2. **ML-based** — Shannon entropy + char distribution + token pattern anomaly. No external model required.
3. **LLM-as-judge** — Claude judges borderline cases (`0.4 < score < 0.7`). Disabled by default (`use_llm=False`); enable when Anthropic API key is configured.

Combined score: `rule_score × 0.6 + ml_score × 0.4`. Blocks if `> 0.65`.

## Configuration

Key environment variables (see `config/.env.example` for full list):

```env
ENVIRONMENT=development
DATABASE_URL=postgresql+asyncpg://sentinel:sentinel_dev@db:5432/sentinel
REDIS_URL=redis://cache:6379/0
SECRET_KEY=change-me-in-production

# Phase feature flags
FEATURE_INJECTION_DETECTION=true
FEATURE_PII_DETECTION=false
FEATURE_GOVERNANCE=false
FEATURE_AGENT_MONITORING=false
FEATURE_OUTPUT_FILTERING=false
FEATURE_RAG_SECURITY=false
```

## Architecture

```
src/
├── main.py              # create_app() factory — CORS, logging, exception handlers
├── config.py            # Settings (pydantic-settings) — all env vars, feature flags
├── database.py          # SQLAlchemy ORM models + get_db async session generator
├── schemas.py           # Pydantic request/response schemas
├── auth.py              # API key generation, hashing, DB verification
├── errors.py            # Custom exception hierarchy (SentinelAIError base)
├── routes.py            # Phase 1 core routes (/api/v1)
├── routes_phase2.py     # Phase 2 gateway routes
├── rate_limiter.py      # Redis-backed rate limiting
├── token_counter.py     # tiktoken-based token counting
├── injection_detector.py# Phase 3: rule + ML + LLM ensemble
├── pii_detector.py      # Phase 4: PII detection via Presidio
├── policy_engine.py     # Phase 5: RBAC/ABAC + compliance
├── model_orchestrator.py# Phase 6: cost/quality-aware LLM routing
└── response_filter.py   # Phase 7: output filtering
```

All exceptions inherit from `SentinelAIError`. A single `except Exception` handler in `main.py` ensures no error leaks as a raw 500.

## Infrastructure

`infrastructure/` currently has a multi-stage `Dockerfile` (uv-based) and
`docker-compose.yml` (Postgres + Redis + API). Kubernetes manifests
(`infrastructure/k8s/` — HPA 3–10 replicas, PodDisruptionBudget
`minAvailable: 2`, NetworkPolicy namespace isolation) are **documented as
Phase 9 work but not yet built** — see `PLANNING.md` for the current
documentation/reality gap and `TASK.md` for the tracked follow-up.

## License

Proprietary. See [LICENSE](LICENSE). All rights reserved.
