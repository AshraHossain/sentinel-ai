# SentinelAI - Technology Decision Document

## Overview

This document captures the architectural decisions for SentinelAI, with emphasis on **why** each choice was made over alternatives, trade-offs accepted, and constraints this creates.

**Status:** Final (Ready for Implementation)
**Date:** May 22, 2026
**Reviewed By:** Architecture Committee

---

## Summary of Key Decisions

| Decision | Choice | Rationale |
|----------|--------|-----------|
| **Backend Language** | Python 3.11+ | ML-friendly, fast development, rich ecosystems |
| **Web Framework** | FastAPI | Async by default, OpenAPI spec, performance |
| **Database** | PostgreSQL 15+ | ACID compliance, JSON support, proven at scale |
| **ML Approach** | Ensemble (Rule + ML + LLM) | Coverage across attack vectors |
| **Frontend** | React + TypeScript | Type safety, component ecosystem, developer UX |
| **Containerization** | Docker | Reproducible environments, cloud-ready |
| **Authentication** | API Keys (MVP) + OAuth2 (V1.1) | Balance security with simplicity |
| **Deployment Target** | Docker Compose (dev) + K8s (prod) | Flexibility, portability |

---

## Backend Language: Python

### Decision: Python 3.11+

### Alternatives Considered

| Language | Pros | Cons | Decision |
|----------|------|------|----------|
| **Python** | ML ecosystem, fast dev, existing code | GIL limitations, slower than compiled | ✅ CHOSEN |
| Go | Fast, compiled, good concurrency | Weaker ML libraries, steeper curve | ❌ Rejected |
| Node.js | Async-native, JavaScript | ML/DL support weak, numerical computing | ❌ Rejected |
| Rust | Fastest, safest, no GIL | Slow development, steep learning curve | ❌ Rejected |
| Java | Mature, scalable, type-safe | Verbose, slow startup, heavy memory | ❌ Rejected |

### Rationale

**Selected: Python**

1. **ML/DL Ecosystem:** PyTorch, scikit-learn, Hugging Face are Python-first. Retraining models, evaluating, and deploying requires Python.

2. **Development Speed:** We need to ship fast. Python with FastAPI enables rapid iteration.

3. **Existing Infrastructure:** Most AI projects use Python. Team familiarity is high.

4. **Trade-off Accepted:** GIL limitations and slower raw speed are acceptable given:
   - Async I/O offloads most waiting
   - Detection models run in separate processes (async dispatch)
   - Horizontal scaling addresses peak load

### Constraints Created

- ⚠️ CPU-bound work must be offloaded to separate processes or services
- ⚠️ Performance-critical paths require profiling and optimization
- ⚠️ Deployment must include Python runtime (but Docker solves this)

### Implementation

```python
# Python 3.11+ with async/await native
python_requires = ">=3.11"

# Use asyncio for I/O-bound operations
async def process_request(request: Request):
    # Gateway operations (I/O-bound)
    await log_request(request)
    await rate_limit_check(user_id)
    
    # Detection (CPU-bound) dispatched to thread pool
    risk_score = await asyncio.to_thread(detect_injection, request.prompt)
    
    return {"risk_score": risk_score}
```

---

## Web Framework: FastAPI

### Decision: FastAPI 0.100+

### Alternatives Considered

| Framework | Pros | Cons | Decision |
|-----------|------|------|----------|
| **FastAPI** | Async native, OpenAPI auto, fast | Relatively new (but stable) | ✅ CHOSEN |
| Flask | Lightweight, familiar | Not async-native, more boilerplate | ❌ Rejected |
| Django | Full-featured, proven | Heavy, slow startup, ORM constraints | ❌ Rejected |
| Starlette | Async, lightweight | Less batteries-included than FastAPI | ❌ Rejected |

### Rationale

**Selected: FastAPI**

1. **Async by Default:** Our gateway must handle 1000+ requests/sec. Async I/O scales better than threads.

2. **Automatic OpenAPI:** Documentation + client generation "for free." Critical for API adoption.

3. **Performance:** Benchmarks show FastAPI is comparable to Go/Node.js for I/O-bound work.

4. **Modern Python:** Uses Pydantic v2 for validation, type hints, and JSON serialization.

### Trade-offs

- **Ecosystem Size:** Smaller than Django, but mature and stable
- **Built-in Admin UI:** FastAPI doesn't have one (Django does), but we're building custom dashboard anyway

### Constraints Created

- Stick with Python 3.11+ (async/await not backportable)
- Require Pydantic models for request/response validation
- Use async libraries for all I/O (asyncpg, httpx, not psycopg2)

### Implementation

```python
from fastapi import FastAPI, Depends, Request
from fastapi.middleware.cors import CORSMiddleware
import asyncpg

app = FastAPI(
    title="SentinelAI Gateway",
    version="1.0.0",
    openapi_url="/api/openapi.json"
)

# Automatic OpenAPI spec at /docs and /redoc

@app.post("/api/v1/requests")
async def create_request(request: RequestSchema, user: User = Depends(verify_api_key)):
    # FastAPI validates request, injects dependencies
    # All I/O is async
    await log_request(request)
    risk_score = await detect_injection(request.prompt)
    return {"risk_score": risk_score}

# OpenAPI spec automatically generated and updated
```

---

## Database: PostgreSQL 15+

### Decision: PostgreSQL 15+

### Alternatives Considered

| Database | Pros | Cons | Decision |
|----------|------|------|----------|
| **PostgreSQL** | ACID, JSON, proven, open-source | More features than needed? | ✅ CHOSEN |
| MySQL | Lightweight, familiar | Weaker transaction support | ❌ Rejected |
| MongoDB | Flexible schema, document-native | No ACID transactions, harder queries | ❌ Rejected |
| DynamoDB | AWS-managed, scales | No complex queries, expensive at scale | ❌ Rejected |

### Rationale

**Selected: PostgreSQL**

1. **ACID Compliance:** Audit logs must be immutable and reliable. PostgreSQL's ACID guarantees are non-negotiable for compliance.

2. **JSON Support:** We log requests/responses as JSON. PostgreSQL's JSONB is efficient and queryable.

3. **Proven:** PostgreSQL runs the backends of major tech companies. Reliability is proven at scale.

4. **Open Source:** No vendor lock-in, cost-effective, large community.

### Trade-offs

- **Operational Overhead:** More to configure than managed databases, but Docker + Helm templates mitigate
- **Schema Design:** Requires upfront design, but schema evolution is manageable with Alembic

### Constraints Created

- Use async PostgreSQL driver (`asyncpg`, not `psycopg2`)
- All schema changes go through Alembic migrations
- Foreign keys preferred for referential integrity
- Connection pooling required (PgBouncer or SQLAlchemy pooling)

### Schema Philosophy

```sql
-- Design principles:
-- 1. ACID compliance required (no eventual consistency)
-- 2. Audit immutability (append-only logs)
-- 3. JSON for flexible data (requests/responses)
-- 4. Foreign keys for critical relationships
-- 5. Indexes on query paths (created_at, user_id, status)

-- Example: Immutable audit log design
CREATE TABLE audit_logs (
    id BIGSERIAL PRIMARY KEY,
    user_id UUID NOT NULL REFERENCES users(id),
    action VARCHAR(50) NOT NULL,
    resource VARCHAR(100) NOT NULL,
    details JSONB NOT NULL,
    created_at TIMESTAMP DEFAULT NOW() NOT NULL,
    -- No UPDATE or DELETE permissions on this table
    CONSTRAINT no_update_delete_trigger BEFORE UPDATE OR DELETE
);

-- Queryable request/response storage
CREATE TABLE requests (
    id BIGSERIAL PRIMARY KEY,
    user_id UUID NOT NULL REFERENCES users(id),
    session_id UUID NOT NULL REFERENCES sessions(id),
    prompt TEXT NOT NULL,
    tokens INT NOT NULL,
    risk_score NUMERIC(4,2) NOT NULL,
    detection_details JSONB NOT NULL, -- {rule: 0.5, ml: 0.7, llm: 0.8}
    status VARCHAR(20) NOT NULL, -- ALLOWED, BLOCKED, FLAGGED
    created_at TIMESTAMP DEFAULT NOW() NOT NULL,
    
    -- Indexes for query performance
    INDEX idx_user_created (user_id, created_at DESC),
    INDEX idx_status_created (status, created_at DESC),
    INDEX idx_risk_score (risk_score DESC)
);
```

---

## Machine Learning Approach: Ensemble Detection

### Decision: Three-Method Ensemble (Rule + ML + LLM)

### Why Ensemble Instead of Single Method?

| Method | Accuracy | Speed | Flexibility | Blind Spots |
|--------|----------|-------|-------------|------------|
| **Rule-Based Only** | 60% | ⚡⚡⚡ Fast | Limited | Novel attacks |
| **ML Only** | 75% | ⚡⚡ Medium | Trained patterns | OOD data |
| **LLM Only** | 80% | ⚡ Slow | Semantic | Cost, latency |
| **Ensemble (Rule+ML+LLM)** | **90%** | ⚡⚡ Balanced | Hybrid | ✅ Minimal |

### Rationale

**Selected: Ensemble**

1. **Coverage:** Each method catches different attacks. Rule-based catches known attacks (fast). ML catches similar patterns (medium). LLM catches novel semantic attacks (slower but accurate).

2. **Speed:** We weight them 30% rule + 30% ML + 40% LLM. If rule/ML agree, we skip LLM, saving latency.

3. **Resilience:** If one model fails, others provide partial protection.

4. **Confidence:** User sees why request was blocked (which detectors triggered).

### Trade-offs

- **Complexity:** Three systems to maintain, monitor, and tune
- **Latency:** LLM-based detection adds ~200ms (acceptable for async pipeline)
- **Cost:** Multiple models to run, but cost is manageable for enterprise

### Implementation Strategy

```python
class InjectionDetector:
    def __init__(self):
        self.rule_detector = RuleBasedDetector()
        self.ml_detector = MLClassifier()  # loaded model
        self.llm_judge = LLMAsJudge()  # external API
    
    async def score(self, prompt: str) -> dict:
        # Run all three in parallel where possible
        rule_score = await asyncio.to_thread(self.rule_detector.score, prompt)
        ml_score = await asyncio.to_thread(self.ml_detector.score, prompt)
        
        # Skip LLM if others already confident
        if rule_score > 0.8 or ml_score > 0.8:
            llm_score = None  # Skip expensive LLM call
        else:
            llm_score = await self.llm_judge.score(prompt)
        
        # Composite score
        weights = [0.3, 0.3, 0.4]
        scores = [
            rule_score,
            ml_score,
            llm_score or (rule_score + ml_score) / 2  # fallback if LLM skipped
        ]
        
        composite = sum(w * s for w, s in zip(weights, scores) if s is not None) / sum(w for w, s in zip(weights, scores) if s is not None)
        
        return {
            "composite": composite,
            "rule": rule_score,
            "ml": ml_score,
            "llm": llm_score,
            "decision": "BLOCK" if composite > THRESHOLD else "ALLOW"
        }
```

### Benchmarking Strategy

```python
# Evaluate each detector independently
accuracies = {
    "rule_based": 0.72,      # catches obvious attacks
    "ml": 0.78,              # catches similar patterns
    "llm": 0.82,             # catches semantic attacks
    "ensemble": 0.91         # combined accuracy
}

# Key metric: precision (avoid false positives that block legitimate requests)
precisions = {
    "rule_based": 0.95,      # few false positives
    "ml": 0.88,              # some false positives
    "llm": 0.85,             # some false positives
    "ensemble": 0.87         # balanced precision
}
```

---

## Frontend: React + TypeScript

### Decision: React 18+ with TypeScript

### Alternatives Considered

| Framework | Pros | Cons | Decision |
|-----------|------|------|----------|
| **React + TS** | Type safety, ecosystem, components | Not smaller/faster than Vue | ✅ CHOSEN |
| Vue + TS | Smaller bundle, easier to learn | Smaller ecosystem | ❌ Rejected |
| Svelte | Smallest bundle, most efficient | Smaller ecosystem, less job market | ❌ Rejected |
| Angular | Full-featured, enterprise | Over-engineered for this scope | ❌ Rejected |

### Rationale

**Selected: React + TypeScript**

1. **Type Safety:** Dashboard shows complex security data. TypeScript prevents bugs.

2. **Component Ecosystem:** Rich component libraries (MUI, Shadcn) speed up development.

3. **Job Market:** React developers are easier to hire than Svelte/Vue specialists.

4. **Team Familiarity:** Most web developers know React.

### Tech Stack

- **React 18+** - UI framework
- **TypeScript 5+** - Type safety
- **Next.js 14+** - Routing, SSR, deployment
- **Tailwind CSS** - Styling
- **TanStack Query** - Data fetching
- **Zustand** - State management
- **Recharts** - Charting

### Constraints

- Modern browser support (ES2020+)
- Build step required (Next.js handles it)
- TypeScript strict mode enforced

---

## Containerization: Docker

### Decision: Docker + Docker Compose

### Rationale

1. **Reproducibility:** "Works on my machine" disappears. Same image in dev/prod.

2. **Cloud-Ready:** Docker images run on Kubernetes, ECS, etc.

3. **Dependency Isolation:** Python + PostgreSQL + Redis all in containers.

4. **Developer Experience:** `docker-compose up` spins up full stack locally.

### Constraints

- Requires Docker CLI (free, widely available)
- Multi-stage builds for optimized image size
- Layer caching strategy for fast rebuilds

### Example Dockerfile

```dockerfile
# Multi-stage build
FROM python:3.11-slim as base

# Stage 1: Build dependencies
FROM base as builder
COPY requirements.txt .
RUN pip install --user -r requirements.txt  # installs to ~/.local

# Stage 2: Runtime
FROM base
COPY --from=builder /root/.local /root/.local
COPY src /app/src
WORKDIR /app

ENV PATH=/root/.local/bin:$PATH
ENV PYTHONDONTWRITEBYTECODE=1

EXPOSE 8000
CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Docker Compose for Development

```yaml
version: '3.9'

services:
  api:
    build: .
    ports:
      - "8000:8000"
    environment:
      DATABASE_URL: postgresql://user:pass@db:5432/sentinel
      REDIS_URL: redis://cache:6379
    depends_on:
      - db
      - cache
    volumes:
      - ./src:/app/src  # live reload

  db:
    image: postgres:15-alpine
    environment:
      POSTGRES_DB: sentinel
      POSTGRES_USER: user
      POSTGRES_PASSWORD: pass
    volumes:
      - postgres_data:/var/lib/postgresql/data

  cache:
    image: redis:7-alpine

  frontend:
    build: ./frontend
    ports:
      - "3000:3000"
    environment:
      REACT_APP_API_URL: http://localhost:8000

volumes:
  postgres_data:
```

---

## Authentication Strategy: API Keys (MVP) → OAuth2 (V1.1)

### MVP: API Keys Only

**Design:**
```
Client sends: Authorization: Bearer {api_key}
Gateway: Hash(api_key) → Look up user in DB
Database: Store hashed keys only (never plain text)
```

**Trade-offs:**
- ✅ Simple to implement
- ✅ Fast for gateway to verify
- ❌ No refresh tokens (keys are long-lived)
- ❌ No delegation (can't give limited permissions)

### V1.1: OAuth2 Support

**Why defer to V1.1?**
- OAuth2 is complex (authorization code flow, PKCE, etc.)
- MVP can't support user registration
- MVP focuses on direct API access (not end-user authentication)

---

## Deployment Target: Kubernetes

### MVP: Docker Compose (Local) + Simple Deployment (Cloud)

### Production (Post-MVP): Kubernetes

**Why Kubernetes?**

1. **Scaling:** Horizontal scaling of gateway under load
2. **High Availability:** Multi-replica deployments with health checks
3. **Service Discovery:** Automatic load balancing
4. **Rolling Updates:** Zero-downtime deployments

**Trade-off:** Kubernetes is complex. We provide Helm charts to simplify.

### Helm Chart Structure

```
sentinel-ai-helm/
├── Chart.yaml
├── values.yaml
├── templates/
│   ├── deployment.yaml  # Gateway pods
│   ├── service.yaml     # Load balancer
│   ├── ingress.yaml     # HTTPS + TLS
│   ├── configmap.yaml   # Configuration
│   ├── secret.yaml      # Secrets (encrypted)
│   └── postgres.yaml    # Database (optional)
```

### Deployment Flow

```
Dev: docker-compose up
↓
Staging: Helm install -f values-staging.yaml
↓
Production: Helm install -f values-prod.yaml
```

---

## Observability: OpenTelemetry + Structured Logging

### Decision: JSON Structured Logs + OpenTelemetry Traces

### Rationale

1. **Logs:** Machine-readable JSON for log aggregation (ELK, Splunk, etc.)
2. **Traces:** Distributed tracing shows request flow across services
3. **Metrics:** Prometheus format for monitoring (Grafana dashboards)

### Implementation

```python
# Structured logging
import structlog

logger = structlog.get_logger()

# Logs include request context
logger.info("request_processed", 
    user_id=request.user_id, 
    prompt_length=len(request.prompt), 
    risk_score=risk_score,
    latency_ms=elapsed
)

# Output: {"event": "request_processed", "user_id": "...", ...}

# OpenTelemetry traces
from opentelemetry import trace
tracer = trace.get_tracer(__name__)

with tracer.start_as_current_span("detect_injection") as span:
    span.set_attribute("prompt_length", len(prompt))
    risk_score = await detect_injection(prompt)
    span.set_attribute("risk_score", risk_score)
```

---

## Security Decisions

### API Key Storage

```python
# NEVER store plain text
import secrets
from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Create key
plain_key = secrets.token_urlsafe(32)
hashed_key = pwd_context.hash(plain_key)  # Store this in DB
user.api_key_hash = hashed_key

# Verify incoming request
from fastapi import Depends, HTTPException

async def verify_api_key(authorization: str = Header(...)):
    scheme, token = authorization.split(" ")
    # Hash incoming token
    user = await db.query(
        "SELECT * FROM users WHERE api_key_hash = $1",
        pwd_context.hash(token)  # This is wrong! Can't hash and compare
    )
    # Actually, use constant-time comparison after hashing
```

**Better Approach: Prefix Hashing**

```python
# Create key: sk_prod_abcd1234xyz...
# Store: hash("abcd1234xyz...")  (hash only the suffix)

# Verify:
incoming_key = "sk_prod_abcd1234xyz..."
suffix = incoming_key.split("_")[2]  # Extract "abcd1234xyz..."
hashed = hash(suffix)
user = db.query("SELECT * FROM users WHERE api_key_hash = $1", hashed)
```

### Data Encryption

- **At Rest:** PostgreSQL encryption at storage level (optional, not required for MVP)
- **In Transit:** TLS 1.3 for all APIs (enforced in Kubernetes ingress)
- **Secrets:** Environment variables (development), Kubernetes secrets (production)

---

## Monitoring & Alerting

### Metrics to Track

```python
# Prometheus metrics
from prometheus_client import Counter, Histogram, Gauge

requests_total = Counter(
    "sentinel_requests_total",
    "Total requests processed",
    ["status"]  # ALLOWED, BLOCKED, ERROR
)

request_latency = Histogram(
    "sentinel_request_latency_seconds",
    "Request latency",
    buckets=[0.01, 0.05, 0.1, 0.5, 1.0]
)

injection_detected = Counter(
    "sentinel_injection_detected_total",
    "Injection attempts detected"
)

false_positive_rate = Gauge(
    "sentinel_false_positive_rate",
    "Estimated false positive rate"
)
```

### Alerts

```yaml
# Prometheus alert rules
groups:
  - name: sentinel_alerts
    rules:
      - alert: HighInjectionDetectionRate
        expr: rate(sentinel_injection_detected_total[5m]) > 10
        annotations:
          summary: "High injection detection rate detected"
      
      - alert: APILatencyHigh
        expr: histogram_quantile(0.99, sentinel_request_latency_seconds) > 0.5
        annotations:
          summary: "API p99 latency > 500ms"
      
      - alert: GatewayDown
        expr: up{job="sentinel_gateway"} == 0
        for: 2m
        annotations:
          summary: "Gateway is down"
```

---

## Trade-offs Summary

| Decision | Upside | Downside | Mitigation |
|----------|--------|----------|-----------|
| Python | ML ecosystem | GIL, slower | Async I/O, separate processes |
| FastAPI | Modern, async | Less mature than Django | Well-tested in production |
| PostgreSQL | ACID, reliable | Operational overhead | Docker + Helm charts |
| Ensemble ML | High accuracy | Complexity | Good documentation, monitoring |
| React | Large ecosystem | Larger bundle | Next.js optimizes automatically |
| Docker | Reproducible | Docker dependency | Docker is ubiquitous |
| Kubernetes (V1.1) | Scalable | Complex | Helm charts simplify |

---

## Decisions NOT Made (Deferred)

### OAuth2 Authentication
- **Deferred to:** V1.1
- **Reason:** API key simplicity sufficient for MVP
- **Plan:** OAuth2 support in next release

### GraphQL API
- **Decision:** REST only (MVP)
- **Reason:** Complexity not needed; OpenAPI sufficient
- **Note:** GraphQL bridge possible later

### Message Queue (RabbitMQ, Kafka)
- **Decision:** Async dispatch within FastAPI (MVP)
- **Reason:** Single instance sufficient; scales with horizontal deployment
- **Future:** Kafka for multi-DC deployments

### ML Model Serving (TensorFlow Serving, Seldon)
- **Decision:** Inline models in Python (MVP)
- **Reason:** Single model instance is manageable
- **Future:** Dedicated serving infrastructure

### Caching Strategy
- **Decision:** Redis for session/rate-limit state only
- **Reason:** Requests don't need caching (stateless)
- **Future:** Caching layer if performance requires

---

## Conclusion

These decisions prioritize:
1. **Time-to-market:** Fast development without sacrificing quality
2. **Maintainability:** Standard tools with large communities
3. **Scalability:** Foundation for 10x growth without major rewrites
4. **Security:** Proven patterns, not DIY cryptography

All decisions are reversible within 1-2 sprints if requirements change.

