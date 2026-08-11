# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

SentinelAI is an enterprise AI Security & Governance Platform built as a FastAPI gateway that intercepts, inspects, and governs all AI (LLM) requests. It provides multi-layer prompt injection detection, PII masking, RBAC/ABAC governance, and compliance enforcement.

## Commands

**Note:** `pyproject.toml` lives at the project root (relocated from
`config/` during the SuperClaude Framework migration). `.env.example`
still lives in `config/`.

```bash
# Install dependencies
uv sync

# Run local dev server
uv run uvicorn src.main:app --reload

# Start full stack (postgres + redis + api)
docker-compose -f infrastructure/docker-compose.yml up

# Copy env file before first run
cp config/.env.example .env

# Database migrations
uv run alembic upgrade head
uv run alembic revision --autogenerate -m "description"
uv run alembic downgrade -1

# Run all tests
uv run pytest

# Run a single test file
uv run pytest tests/test_main.py -v

# Run with verbose output and print statements
uv run pytest -vv -s

# Run by marker
uv run pytest -m unit
uv run pytest -m integration

# Code quality (all required before committing)
uv run black src tests          # line length 100
uv run isort src tests          # black profile
uv run flake8 src
uv run mypy src                 # strict mode
uv run bandit -r src

# Security scan
uv run bandit -r src
```

## Architecture

### Request Flow

Every AI request passes through this ordered pipeline:

```
Client → Auth middleware → Rate limiter → Token counter
       → Injection detector (Phase 3) → PII detector (Phase 4)
       → Policy engine (Phase 5) → Model orchestrator (Phase 6)
       → Response filter (Phase 7) → Audit log → LLM
```

### Source Layout (flat under `src/`)

Despite docs referencing `src/api/`, `src/models/`, `src/services/` sub-packages, the actual source is **flat** under `src/`:

| File | Purpose |
|------|---------|
| `main.py` | `create_app()` factory — CORS, logging middleware, exception handlers |
| `config.py` | `Settings` (pydantic-settings) — all env vars, feature flags |
| `routes.py` | Phase 1 core routes (`/api/v1`) |
| `routes_phase2.py` | Phase 2 gateway routes |
| `database.py` | SQLAlchemy ORM models |
| `schemas.py` | Pydantic request/response schemas |
| `auth.py` | API key generation, hashing, verification |
| `errors.py` | Custom exception hierarchy |
| `rate_limiter.py` | Redis-backed rate limiting |
| `token_counter.py` | tiktoken-based token counting |
| `metrics_service.py` | Prometheus metrics |
| `injection_detector.py` | Phase 3 detection (rule + ML + LLM ensemble) |
| `pii_detector.py` | Phase 4 PII detection via Presidio |
| `policy_engine.py` | Phase 5 RBAC/ABAC + compliance (HIPAA, PCI, GDPR) |
| `model_orchestrator.py` | Phase 6 cost/quality-aware LLM routing |
| `response_filter.py` | Phase 7 output filtering |

### Phase-Gated Feature Flags

Features are enabled per-phase via `Settings` in `config.py`. Do **not** enable a flag ahead of its phase:

```python
feature_injection_detection: bool = False  # Phase 3
feature_pii_detection: bool = False         # Phase 4
feature_governance: bool = False            # Phase 5
feature_agent_monitoring: bool = False      # Phase 6
feature_output_filtering: bool = False      # Phase 7
feature_rag_security: bool = False          # Phase 8
```

### Injection Detection Pipeline (Phase 3)

Three-stage ensemble in `injection_detector.py` — `InjectionDetectionService`:

1. **Rule-based** (`RuleBasedDetector`) — fast, YARA-like regex patterns, blocks CRITICAL immediately
2. **ML-based** (`MLBasedDetector`) — Shannon entropy + char distribution + token pattern anomaly
3. **LLM-as-judge** (`LLMJudge`) — Claude judges borderline cases (`0.4 < risk_score < 0.7`), expensive, gated by `use_llm=True`

Combined score weighting: `rule_score * 0.6 + ml_score * 0.4`. Threshold for block: `> 0.65`.

### Policy Engine (Phase 5)

`PolicyEngine` in `policy_engine.py` evaluates ordered `Policy` objects (sorted by `.priority` descending). Decisions: `ALLOW / DENY / REQUIRE_APPROVAL / AUDIT_LOG_ONLY`. `ComplianceChecker` enforces HIPAA, PCI-DSS, SOX, GDPR, CCPA constraints.

### Model Orchestration (Phase 6)

`ModelOrchestrator` in `model_orchestrator.py` scores candidates on quality/cost/latency, selects optimal model, and returns `RoutingDecision` with fallbacks. Tier selection: `prompt_length > 5000 → ADVANCED`, `> 2000 → STANDARD`, else `FAST`.

## Key Conventions

**Async I/O**: All I/O operations must be `async`. CPU-bound ML work (e.g., running a detector) must use `asyncio.to_thread()` — never `run_sync_in_threadpool`.

**Type hints**: Strict mypy. No bare `Any`. Always annotate function signatures.

**Logging**: `structlog` only. Include `request_id`, `user_id` context fields. Never log API keys, passwords, or PII.

**Database**: SQLAlchemy ORM only — no raw SQL. All schema changes via Alembic migrations. Index `user_id` and `created_at` on high-traffic tables.

**Tests**: `asyncio_mode = "auto"` in `pyproject.toml` means no `@pytest.mark.asyncio` needed. Tests use SQLite in-memory (`sqlite+aiosqlite:///:memory:`), not a real PostgreSQL instance. Target >85% coverage. Test naming: `test_<function>_<condition>_<expected_result>`.

**Error responses**: Custom exceptions in `errors.py`. HTTP 400/401/403/429/500 with consistent JSON shape.

## Framework conventions

This project follows the SuperClaude Framework structure adopted across the
portfolio:

- **`PLANNING.md`** is the source-of-truth architecture doc — keep it in
  sync with the Architecture section of this file when either changes. It
  also tracks the `infrastructure/k8s/` documentation/reality gap — several
  docs describe Kubernetes manifests that don't exist in the repo yet.
- **`TASK.md`** holds the priority-ordered task list; check it before
  picking up new work.
- **`plugins/`** is the reserved extension point for a real Kubernetes
  deployment plugin and the LLM-as-judge Anthropic integration — see
  `plugins/README.md`.
- **`CONTRIBUTING.md`** documents the development setup (`uv sync`,
  `uv run uvicorn src.main:app --reload`) for contributors.
- Dependency management is **uv**, not Poetry — `pyproject.toml` at the repo
  root + `uv.lock`. Don't reintroduce a `poetry.lock` or `[tool.poetry]`
  section.
