# TASK.md — SentinelAI

Priority task list. See `PLANNING.md` for architecture context.

## High priority

- [ ] **Build `infrastructure/k8s/` manifests** — HPA (3–10 replicas),
  PodDisruptionBudget (`minAvailable: 2`), NetworkPolicy. Docs (README,
  `docs/2026-05-22-PHASE9-PRODUCTION-READY.md`) describe these as if built;
  the directory does not exist yet. This is the biggest doc/reality gap in
  the repo.
- [ ] **Verify and enable Phase 4–8 feature flags one at a time** —
  `pii_detector.py`, `policy_engine.py`, `model_orchestrator.py`, and
  `response_filter.py` all have source code in `src/`, but their feature
  flags default to `False` in `config.py`. Flip and test each
  independently rather than all at once.
- [ ] **Reconcile the Phase 9 production-readiness checklist** —
  `docs/2026-05-22-PHASE9-PRODUCTION-READY.md` has most items pre-checked
  (JWT, circuit breakers, disaster recovery, etc.) but these are not
  verifiable against the current flat `src/` implementation. Audit which
  are real vs. aspirational.

## Medium priority

- [ ] **Wire the LLM-as-judge injection detection path** —
  `InjectionDetectionService`'s `use_llm=True` path judges borderline
  cases (`0.4 < risk_score < 0.7`) via Claude but is disabled by default;
  needs a real Anthropic API key wired through `config.py`.
- [ ] **No automated test run has been verified post-migration** — run
  `uv run pytest --cov=src` against a real Postgres/Redis (or confirm the
  SQLite in-memory test path) now that Poetry → uv migration is complete.

## Low priority / infra

- [x] pyproject.toml relocated from `config/` to repo root.
- [x] License metadata fixed (was Apache-2.0/MIT conflict + placeholder
  repo URL); now proprietary, pointing at the real
  `github.com/AshraHossain/sentinel-ai.git` remote.
- [x] Poetry → uv migration (`uv.lock` committed, `uv sync` verified).
- [x] Dockerfile and `ci-cd.yml` switched from Poetry to uv.
- [ ] Update `scripts/setup.sh`/`setup.ps1`, `docs/DEVELOPMENT-GUIDE.md`,
  and `config/.cursorrules` — still reference `poetry install` in
  prose/example commands (functionally harmless now, since Poetry is no
  longer installed, but stale and worth a cleanup pass).
