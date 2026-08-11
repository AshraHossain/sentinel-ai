# plugins/

Reserved for SuperClaude Framework plugin extensions for this project (e.g.
a real Kubernetes HPA/traffic manager, an external PII/DLP provider, or a
model-routing cost optimizer packaged as plugins).

No plugins are defined yet. SentinelAI's Phase 4–8 detection and governance
logic (`pii_detector.py`, `policy_engine.py`, `model_orchestrator.py`,
`response_filter.py`) already exists in `src/` but is gated off by default
feature flags — see `PLANNING.md` for the exact flag list and the
`infrastructure/k8s/` documentation/reality gap. The intended extension
points are: (1) a Kubernetes deployment plugin that actually builds the HPA
/ PodDisruptionBudget / NetworkPolicy manifests several docs already
describe, and (2) wiring the LLM-as-judge injection detection path to a real
Anthropic API key, each packaged as an installable plugin under this
directory.
