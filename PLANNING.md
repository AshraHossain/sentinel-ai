# PLANNING.md — SentinelAI

## What this is

SentinelAI is an enterprise AI Security & Governance Platform: a FastAPI
gateway that intercepts, inspects, and governs every AI (LLM) request before
it reaches the model. It layers prompt injection detection, PII masking,
RBAC/ABAC policy enforcement, and compliance checks (HIPAA/PCI/GDPR) on top
of a standard request/response cycle.

## Architecture

### Request flow

```
Client → Auth middleware → Rate limiter → Token counter
       → Injection detector (Phase 3) → PII detector (Phase 4)
       → Policy engine (Phase 5) → Model orchestrator (Phase 6)
       → Response filter (Phase 7) → Audit log → LLM
```

### Source layout (flat under `src/`)

Despite some docs referencing `src/api/`, `src/models/`, `src/services/`
sub-packages, the actual source is **flat** under `src/`:

| File | Purpose |
|---|---|
| `main.py` | `create_app()` factory — CORS, logging middleware, exception handlers |
| `config.py` | `Settings` (pydantic-settings) — all env vars, phase feature flags |
| `routes.py` | Phase 1 core routes (`/api/v1`) |
| `routes_phase2.py` | Phase 2 gateway routes |
| `database.py` | SQLAlchemy ORM models |
| `schemas.py` | Pydantic request/response schemas |
| `auth.py` | API key generation, hashing, verification |
| `errors.py` | Custom exception hierarchy (`SentinelAIError` base) |
| `rate_limiter.py` | Redis-backed rate limiting |
| `token_counter.py` | tiktoken-based token counting |
| `metrics_service.py` | Prometheus metrics |
| `injection_detector.py` | Phase 3: rule + ML + LLM-judge ensemble |
| `pii_detector.py` | Phase 4: PII detection via Microsoft Presidio |
| `policy_engine.py` | Phase 5: RBAC/ABAC + compliance (HIPAA, PCI-DSS, SOX, GDPR, CCPA) |
| `model_orchestrator.py` | Phase 6: cost/quality-aware LLM routing |
| `response_filter.py` | Phase 7: output filtering |

### Phase-gated feature flags

The code for phases 3–8 exists in `src/`, but is gated behind flags in
`Settings` (`config.py`) — only phase 3 is enabled by default:

```python
feature_injection_detection: bool = True   # Phase 3 — active
feature_pii_detection: bool = False        # Phase 4
feature_governance: bool = False           # Phase 5
feature_agent_monitoring: bool = False     # Phase 6
feature_output_filtering: bool = False     # Phase 7
feature_rag_security: bool = False         # Phase 8
```

Do **not** enable a flag ahead of its phase being verified/tested.

### Injection detection pipeline (Phase 3)

Three-stage ensemble in `injection_detector.py` — `InjectionDetectionService`:

1. **Rule-based** (`RuleBasedDetector`) — 7 YARA-like pattern categories
   (direct injection, jailbreak, token smuggling, encoding evasion, code
   exec, system prompt leak, context switching). Blocks CRITICAL immediately.
2. **ML-based** (`MLBasedDetector`) — Shannon entropy + char distribution +
   token pattern anomaly. No external model required.
3. **LLM-as-judge** (`LLMJudge`) — Claude judges borderline cases
   (`0.4 < risk_score < 0.7`), disabled by default (`use_llm=False`).

Combined score: `rule_score * 0.6 + ml_score * 0.4`. Blocks if `> 0.65`.

### Policy engine (Phase 5)

`PolicyEngine` in `policy_engine.py` evaluates ordered `Policy` objects
(sorted by `.priority` descending). Decisions: `ALLOW / DENY /
REQUIRE_APPROVAL / AUDIT_LOG_ONLY`. `ComplianceChecker` enforces HIPAA,
PCI-DSS, SOX, GDPR, CCPA constraints.

### Model orchestration (Phase 6)

`ModelOrchestrator` in `model_orchestrator.py` scores candidates on
quality/cost/latency, selects the optimal model, and returns a
`RoutingDecision` with fallbacks. Tier selection: `prompt_length > 5000 →
ADVANCED`, `> 2000 → STANDARD`, else `FAST`.

## Key design constraints

- **Async I/O everywhere** — all I/O must be `async`. CPU-bound ML work
  (e.g. running a detector) must use `asyncio.to_thread()`, never
  `run_sync_in_threadpool`.
- **Strict mypy** — no bare `Any`; every function signature is annotated.
- **`structlog` only** — include `request_id`/`user_id` context fields;
  never log API keys, passwords, or PII.
- **SQLAlchemy ORM only** — no raw SQL; all schema changes via Alembic
  migrations.
- **Tests use SQLite in-memory** (`sqlite+aiosqlite:///:memory:`), not a real
  Postgres instance. `asyncio_mode = "auto"` in `pyproject.toml` means no
  `@pytest.mark.asyncio` decorator is needed.
- **No live model/eval calls in tests** — the LLM-as-judge path is gated
  behind `use_llm=True` and disabled by default.

## Infrastructure — current vs. documented

`infrastructure/` currently contains a `Dockerfile` (multi-stage, uv-based)
and `docker-compose.yml` (Postgres + Redis + API). Several docs (and an
earlier README revision) describe a `infrastructure/k8s/` directory with
HPA/PodDisruptionBudget/NetworkPolicy manifests — **that directory does not
exist in the repo yet**. Kubernetes orchestration is Phase 9 work, tracked
as planned/pending in `docs/2026-05-22-PHASE9-PRODUCTION-READY.md`, not a
built and verified deliverable. Treat any doc that states K8s manifests
exist as aspirational until `infrastructure/k8s/` actually lands.

## Next steps (not yet done)

- Build out `infrastructure/k8s/` (HPA, PodDisruptionBudget, NetworkPolicy)
  to match what the docs already describe — see `plugins/README.md`.
- Enable and verify Phase 4–8 flags one at a time (PII detection, policy
  engine, model orchestrator, response filter, RAG security) rather than
  flipping them all on together.
- Wire the LLM-as-judge path (`use_llm=True`) behind a real Anthropic API
  key for borderline injection cases.
