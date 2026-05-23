# SentinelAI - Milestones & Dependencies

This document maps the critical path, milestones, and inter-phase dependencies for SentinelAI implementation.

---

## Executive Summary

- **Total Duration:** 12-16 months (Phases 1-9)
- **Critical Path:** Phase 1 → Phase 2 → Phase 3 → Phase 9
- **Parallelizable Work:** Phases 3-8 have limited parallelization opportunities
- **Key Bottleneck:** ML model training and benchmarking (Phase 3)

---

## Dependency Graph

```
                         Phase 1
                     (Foundation)
                        (22 days)
                           │
                ┌──────────┴──────────┐
                │                     │
            Phase 2              Phase 2A
         (AI Gateway)         (Optional:
          (25 days)           OAuth2)
              │
    ┌─────────┼─────────────────────────┐
    │         │                         │
Phase 3    Phase 4                Phase 5
(Injection (PII Detection)    (Governance)
Detection) (25 days)          (22 days)
(42 days)                         │
    │         │                   │
    │         │            ┌──────┴─────┐
    │         │            │            │
    │         │        Phase 6       (Optional:
    │         │     (Agent Security) Advanced
    │         │        (20 days)     Policies)
    │         │            │
    │         │            │
    ├─────────┼────────────┤
    │         │            │
    │      Phase 7      Phase 8
    │    (AI Firewall) (RAG Security)
    │     (28 days)     (25 days)
    │         │            │
    └─────────┼────────────┘
              │
            Phase 9
       (Attack Simulator)
          (33 days)

Total: 242 working days (≈12 months with buffers)
```

---

## Critical Path Analysis

### Path 1: Core Security
```
Phase 1 (22d) → Phase 2 (25d) → Phase 3 (42d) → Phase 9 (33d)
Total: 122 days

This is the critical path. Any delay cascades to final delivery.
```

### Path 2: Parallel Detection
```
Phase 1 (22d) → Phase 2 (25d) → Phase 4 (25d) → Phase 9 (33d)
Total: 105 days

PII detection can run in parallel with injection detection (Phase 3),
but Phase 9 waits for both to complete.
```

### Path 3: Monitoring & Governance
```
Phase 1 → Phase 2 → Phase 5 (22d) → Phase 6 (20d)
Total: 89 days (does not block Phase 9)

Governance and monitoring can proceed independently.
```

### Longest Path (Critical Path)
**Phase 1 → Phase 2 → Phase 3 → Phase 9 = 122 days**

All slack in the project comes from parallelizable phases.

---

## Milestone Timeline

### Milestone 1: Core Infrastructure Ready
**Target Date:** June 5, 2026 (22 days)
**Phase:** Phase 1 (Foundation)

**Deliverables:**
- ✅ Monorepo structure working
- ✅ FastAPI app with health checks
- ✅ PostgreSQL schema and migrations
- ✅ Docker Compose stack
- ✅ CI/CD pipeline (GitHub Actions)
- ✅ Test framework with baseline coverage

**Success Criteria:**
- `docker-compose up` works end-to-end
- All tests pass (target 85%+ coverage)
- All code follows style guide (Black, flake8)
- README with setup instructions

**Blockers to Address Before Starting Phase 2:**
- ❌ Infrastructure must be solid
- ❌ Testing patterns established
- ❌ CI/CD must be reliable

---

### Milestone 2: Gateway Operational
**Target Date:** August 15, 2026 (45 days from start, +25 days from M1)
**Phases:** Phase 1 + Phase 2

**Deliverables:**
- ✅ API gateway intercepting all requests
- ✅ Authentication (API keys)
- ✅ Rate limiting enforced
- ✅ Token counting functional
- ✅ Request/response logging
- ✅ Session management
- ✅ OpenTelemetry tracing
- ✅ Dashboard prototype (basic metrics)

**Success Criteria:**
- Gateway handles 1000+ req/sec
- p99 latency < 500ms
- Rate limiting works accurately
- Logs are structured and queryable
- Prometheus metrics available

**Blockers to Address Before Phase 3:**
- ❌ Gateway must be stable
- ❌ Logging infrastructure must handle volume

---

### Milestone 3: Detection Systems Live
**Target Date:** November 15, 2026 (115 days from start, +70 days from M2)
**Phases:** Phase 1-3

**Deliverables:**
- ✅ Rule-based injection detection (500+ patterns)
- ✅ ML classifier model trained and evaluated
- ✅ LLM-as-a-judge implementation
- ✅ Composite risk scoring engine
- ✅ Injection benchmark dataset (1000+ samples)
- ✅ Attack simulator (basic)
- ✅ Gateway integration

**Success Criteria:**
- Precision > 85% on benchmark
- False positive rate < 5%
- Detection latency < 500ms
- Benchmark dataset published
- Detection works end-to-end

**Blockers to Address Before Phase 4:**
- ❌ Models must meet accuracy thresholds
- ❌ Latency must be acceptable for production

---

### Milestone 4: Advanced Detections & Governance
**Target Date:** February 15, 2027 (180 days from start, +65 days from M3)
**Phases:** Phase 1-5

**Deliverables:**
- ✅ PII/sensitive data detection (Phase 4)
  - Presidio integration
  - Custom NER models
  - Redaction & masking
- ✅ Governance engine (Phase 5)
  - RBAC/ABAC implementation
  - Policy engine (OPA)
  - Approval workflows
  - Audit logging

**Success Criteria:**
- PII detection > 95% accuracy
- Policies evaluating in < 100ms
- Approval workflows operational
- Compliance reports automated

---

### Milestone 5: Monitoring & Security
**Target Date:** May 15, 2027 (230 days from start, +50 days from M4)
**Phases:** Phase 1-7

**Deliverables:**
- ✅ Agent security monitoring (Phase 6)
  - Tool call logging
  - Privilege escalation detection
  - Anomaly detection
- ✅ Output filtering (Phase 7)
  - Toxicity detection
  - Hallucination filtering
  - Output risk scoring

**Success Criteria:**
- Agent monitoring 100% coverage
- Toxicity: 90%+ accuracy
- Hallucination: 80%+ accuracy
- False positive < 5%

---

### Milestone 6: Full Stack Integration
**Target Date:** June 30, 2027 (265 days from start, +35 days from M5)
**Phases:** Phase 1-8

**Deliverables:**
- ✅ RAG security integration (Phase 8)
  - Document validation
  - Embedding anomaly detection
  - Trust scoring
  - End-to-end RAG protection

**Success Criteria:**
- Poisoned documents detected (90%+ accuracy)
- Embedding anomalies caught
- RAG pipeline protected end-to-end

---

### Milestone 7: Red Team Ready
**Target Date:** August 15, 2027 (298 days from start, +33 days from M6)
**Phases:** Phase 1-9

**Deliverables:**
- ✅ Attack simulator (Phase 9)
  - 170+ attack scenarios
  - Automated simulation runs
  - Comprehensive reporting
  - Remediation recommendations

**Success Criteria:**
- All 170+ attack scenarios functional
- Simulation automation working
- Reports generated automatically
- Blind spots identified

---

## Phase Parallelization Strategy

### Parallel Tracks

#### Track A: Core Platform (Critical Path)
- Phase 1 → Phase 2 → Phase 3 → Phase 9
- **12 weeks** with full team focus

#### Track B: Detections (Parallel with Phase 3)
- Phase 1 → Phase 2 → Phase 4 (in parallel with Phase 3)
- **3-4 weeks** starting week 7 (during Phase 3)
- **Dependency:** Phase 2 must be complete
- **Team:** Separate ML team

#### Track C: Governance (Parallel with Phases 3-4)
- Phase 1 → Phase 2 → Phase 5 (in parallel with Phases 3-4)
- **4 weeks** starting week 7
- **Dependency:** Phase 2 must be complete
- **Team:** Backend engineer + security architect

#### Track D: Monitoring (After Phase 2)
- Phase 1 → Phase 2 → Phase 6 (after Phase 3)
- **3 weeks** starting week 12
- **Team:** Separate backend engineer

#### Track E: Filtering (After Phase 3)
- Phase 1 → Phase 2 → Phase 3 → Phase 7
- **4 weeks** starting week 16
- **Team:** ML team

#### Track F: RAG (After Phase 2)
- Phase 1 → Phase 2 → Phase 8 (can start week 8)
- **4 weeks** starting week 9
- **Dependency:** Phase 2 only
- **Team:** ML team

### Team Allocation Per Track

```
Weeks 1-3 (Phase 1):
  - 8 people (all hands)

Weeks 4-6 (Phase 2):
  - 5 backend + 1 frontend + 1 DevOps = 7 people

Weeks 7-12 (Phases 3-5, parallel):
  Track A (Phase 3): 2 ML engineers
  Track B (Phase 4): 2 ML engineers
  Track C (Phase 5): 1 backend + 1 security
  Track D (Monitoring): 1 backend

Total: 6-7 concurrent

Weeks 13-16 (Phases 6-8, parallel):
  Track A (Phase 6): 1 backend
  Track E (Phase 7): 2 ML engineers
  Track F (Phase 8): 2 ML engineers

Total: 5 concurrent

Weeks 17-20 (Phase 9):
  Track A (Phase 9): 2 security researchers + 1 ML
  Track B (Dashboard): 1 frontend

Total: 3-4 concurrent
```

---

## Dependency Constraints

### Hard Dependencies (Must Complete Before Next)

| Dependency | Blocks | Reason |
|-----------|--------|--------|
| Phase 1 | All | Foundation required |
| Phase 2 | Phase 3, 4, 5 | Gateway is central |
| Phase 3 | Phase 9 | Detection needed for red team |
| Phase 7 | Phase 9 | Output filtering needed for evaluation |

### Soft Dependencies (Beneficial But Not Required)

| Dependency | Helps | Reason |
|-----------|-------|--------|
| Phase 3 | Phase 8 (RAG) | Similar detection patterns |
| Phase 4 | Phase 5 (Governance) | Data handling policies |
| Phase 6 | Phase 9 (Simulator) | Agent manipulation attack patterns |

### Optional Dependencies

| Dependency | Nice-to-Have | Reason |
|-----------|---------|--------|
| Phase 5 (Governance) | Phase 3-9 | Can use JSON config instead of policies |
| OAuth2 | Phase 2 | Can defer to V1.1 |

---

## Critical Path Slack Analysis

### Total Project Slack: 4-6 weeks

```
Planned Duration: 20 weeks
Optimistic Duration: 16 weeks (85% of estimates)
Pessimistic Duration: 24 weeks (115% of estimates)

Critical Path Slack:
- Phase 1: 0 days (blocked by others)
- Phase 2: 0 days (blocks Phase 3 & 9)
- Phase 3: 0 days (long phase, lots of ML work)
- Phase 9: 0 days (final milestone)

Non-Critical Path Slack (can slip without impact):
- Phase 4: 20 days slack (can slip 3 weeks)
- Phase 5: 25 days slack (can slip 3.5 weeks)
- Phase 6: 30 days slack (can slip 4+ weeks)
- Phase 7: 15 days slack (can slip 2+ weeks)
- Phase 8: 25 days slack (can slip 3.5 weeks)
```

### Risk Mitigation

**If Phase 3 Delays (ML Model Training):**
- Impact: 1 week delay = 1 week project delay
- Mitigation: Start model training early, validate data quality, have fallback simpler model

**If Phase 2 Delays (Gateway):**
- Impact: 1 week delay = cascades to all other phases
- Mitigation: Start Phase 2 early, fully staff, minimal changes in scope

**If Phase 1 Delays:**
- Impact: 1 week delay = 1 week project delay
- Mitigation: Full team on infrastructure, infrastructure as code, CI/CD early

---

## Milestone Tracking

### Weekly Status Report Template

```
Week #: [Date Range]
Milestone: [Target Milestone]
Progress: [% Complete]

Completed This Week:
- [ ] Task 1
- [ ] Task 2

In Progress:
- [ ] Task 3
- [ ] Task 4

Blocked:
- [ ] Task 5 (Blocker: [description])

On Schedule? [ ] Yes [ ] At Risk [ ] Behind
Days Remaining: [XX]

Next Week Plan:
- Task A
- Task B
- Task C
```

### Red Flags

🚩 **Phase 1 Running Over:** Stop and reassess (blocks everything)
🚩 **Phase 2 Not Closing:** Stop Phase 3 and help finish Phase 2
🚩 **Phase 3 Accuracy Below 80%:** Need more data or model changes
🚩 **Phase 9 Not Starting on Schedule:** Indicates earlier delays cascaded

---

## Go/No-Go Criteria for Each Milestone

### Milestone 1 Go/No-Go
✅ **Go if:**
- Infrastructure automated (docker-compose works)
- CI/CD pipeline is green
- Core API endpoints respond
- 85%+ test coverage achieved

❌ **No-Go if:**
- Manual steps required to set up dev environment
- Flaky tests (> 5% failure rate)
- Code style enforcement missing

### Milestone 2 Go/No-Go
✅ **Go if:**
- Gateway handles 1000+ req/sec
- Rate limiting accurate
- All requests logged
- Dashboard shows metrics

❌ **No-Go if:**
- Latency p99 > 500ms
- Rate limiting not working
- Logs not queryable

### Milestone 3 Go/No-Go
✅ **Go if:**
- Model precision > 85%
- False positive rate < 5%
- Detection latency < 500ms
- Benchmark dataset published

❌ **No-Go if:**
- Model precision < 80%
- Too many false positives (> 10%)
- Latency unacceptable for production

### Milestone 4 Go/No-Go
✅ **Go if:**
- PII detection > 95% accurate
- Policies enforceable
- Approval workflows working

❌ **No-Go if:**
- PII detection missing common types
- Governance policies too slow (> 200ms)

---

## Schedule Assumptions

### Work Days Per Week
- Monday - Friday: 5 working days
- Holidays: 11 US holidays (deducted from timeline)
- Vacation: 15 days per engineer per year (included in estimates)

### Ramp-Up Period
- Week 1: 60% productivity (onboarding)
- Week 2: 80% productivity
- Week 3+: 100% productivity

### Meeting/Admin Overhead
- Daily standup: 15 min/day
- Weekly planning: 1 hour/week
- Biweekly demos: 1 hour/week
- Total: ~3 hours/week or ~6% overhead

### Buffer
- Built into phase estimates: 10-15% cushion
- Contingency at project level: 4-6 weeks

---

## Phase Gate Review Meetings

Before moving to next phase, schedule a gate review:

### Gate Review Checklist

- [ ] All issues in current phase closed
- [ ] Test coverage > 85%
- [ ] Code review completed
- [ ] Documentation updated
- [ ] Performance benchmarks met
- [ ] Security review passed
- [ ] Deployment tested
- [ ] Stakeholder sign-off

### Meeting Attendees
- Project lead
- Tech lead for phase
- Security lead
- Product owner
- DevOps lead

### Decision Options
- ✅ **Proceed to next phase** (all criteria met)
- ⚠️ **Proceed with conditions** (minor issues addressed in parallel)
- ❌ **Hold and remediate** (major issues blocking progress)

---

## Conclusion

The critical path is **Phase 1 → Phase 2 → Phase 3 → Phase 9** (122 days).

All other phases have 2-4 weeks of slack and can be delayed without impacting delivery, as long as they complete before Phase 9.

Key to success:
1. **Finish Phase 1 on time** (foundation is critical)
2. **Keep Phase 2 tight** (gateway unblocks everything)
3. **Start Phase 3 data prep early** (ML training is long pole)
4. **Parallelize Phases 4-8** (they don't block each other)

If you stick to the timeline and maintain team focus, delivery by August 15, 2027 is achievable.

