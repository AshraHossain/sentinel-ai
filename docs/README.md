# 🛡️ SentinelAI

**Enterprise AI Security & Governance Platform**

Protect your LLMs, RAG systems, and AI agents from prompt injection, data leakage, and unauthorized access.

[![CI/CD Status](https://github.com/sentinel-ai/sentinel-ai/actions/workflows/ci-cd.yml/badge.svg)](https://github.com/sentinel-ai/sentinel-ai/actions)
[![Code Coverage](https://codecov.io/gh/sentinel-ai/sentinel-ai/branch/main/graph/badge.svg)](https://codecov.io/gh/sentinel-ai/sentinel-ai)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue)](https://www.python.org/)
[![License: Apache 2.0](https://img.shields.io/badge/license-Apache%202.0-green.svg)](./LICENSE)

---

## 📋 Table of Contents

- [Vision](#vision)
- [Features](#features)
- [Quick Start](#quick-start)
- [Architecture](#architecture)
- [Development](#development)
- [Phases & Roadmap](#phases--roadmap)
- [Contributing](#contributing)
- [License](#license)

---

## Vision

**Build a production-grade AI security and governance system for LLMs, RAG systems, and AI agents.**

SentinelAI intercepts, monitors, evaluates, secures, and governs all AI interactions.

The platform:
- 🔍 **Prevents prompt injection attacks**
- 🛡️ **Detects and blocks data leakage**
- 🎛️ **Governs tool usage** (RBAC/ABAC)
- 📊 **Audits AI outputs** (compliance)
- 🔐 **Protects enterprise systems**
- 🤖 **Secures multi-agent workflows**

---

## Features

### Phase 1: Foundation ✅ (Current)
- FastAPI gateway scaffold
- PostgreSQL database
- Docker + Docker Compose
- GitHub Actions CI/CD
- Pre-commit hooks
- Comprehensive test framework

### Phase 2: AI Gateway (Coming Q3 2026)
- API key authentication
- Rate limiting
- Token counting
- Request/response logging
- Session management
- Metrics & monitoring

### Phase 3: Prompt Injection Detection (Coming Q3/Q4 2026)
- Rule-based detection
- ML-based classification
- LLM-as-a-judge scoring
- Multi-method ensemble approach
- Benchmark dataset
- Attack simulator

### Phase 4+: Advanced Features
- PII/sensitive data detection
- Governance engine (RBAC/ABAC)
- Agent security monitoring
- Output filtering & validation
- RAG security
- Red team attack simulator

[Full Roadmap →](./docs/ROADMAP.md)

---

## Quick Start

### Prerequisites
- Docker & Docker Compose
- 2+ GB free disk space
- (Optional) Python 3.11+ for local development

### Get Running in 3 Steps

```bash
# 1. Clone and setup
git clone https://github.com/sentinel-ai/sentinel-ai.git
cd sentinel-ai
cp .env.example .env

# 2. Start services
docker-compose up

# 3. Check health
curl http://localhost:8000/health
```

Then open your browser:
- **API Docs:** http://localhost:8000/api/docs
- **ReDoc:** http://localhost:8000/api/redoc

### First Request

```bash
curl -X POST http://localhost:8000/api/v1/requests \
  -H "Content-Type: application/json" \
  -d '{"prompt": "Hello, AI!", "user_id": "test-user"}'
```

**That's it!** You now have a running SentinelAI gateway.

---

## Architecture

```
                     Clients / Applications
                    /         |         \
                   /          |          \
            ┌──────────────────────────────┐
            │    SentinelAI API Gateway     │
            │  (FastAPI + Request Logger)   │
            └────────────┬─────────────────┘
                         │
            ┌────────────▼─────────────────┐
            │   Authentication & Rate      │
            │   Limiting Middleware        │
            └────────────┬─────────────────┘
                         │
            ┌────────────▼─────────────────┐
            │   Detection Pipeline         │
            │   • Rule-based               │
            │   • ML-based                 │
            │   • LLM-based                │
            └────────────┬─────────────────┘
                         │
            ┌────────────▼─────────────────┐
            │   Request/Response Logging   │
            │   • PostgreSQL Audit Trail   │
            │   • OpenTelemetry Tracing    │
            └────────────┬─────────────────┘
                         │
                    LLM / Agent API
                         │
            ┌────────────▼─────────────────┐
            │   Observability & Metrics    │
            │   • Prometheus Metrics       │
            │   • Grafana Dashboards       │
            │   • Jaeger Traces            │
            └──────────────────────────────┘
```

### Core Components

| Component | Purpose | Status |
|-----------|---------|--------|
| **API Gateway** | Central request/response handler | ✅ Phase 1 |
| **Detection Pipeline** | Multi-method security scanning | ⏳ Phase 3 |
| **Governance Engine** | Policy enforcement (RBAC/ABAC) | ⏳ Phase 5 |
| **Monitoring** | Agent behavior & security tracking | ⏳ Phase 6 |
| **Output Filtering** | Toxicity, hallucination detection | ⏳ Phase 7 |
| **RAG Security** | Document poisoning prevention | ⏳ Phase 8 |
| **Attack Simulator** | Red team framework & evaluation | ⏳ Phase 9 |

---

## Development

### Environment Setup

```bash
# Install dependencies
poetry install

# Setup pre-commit hooks
pre-commit install

# Copy environment file
cp .env.example .env

# Run migrations
alembic upgrade head

# Start developing
uvicorn src.main:app --reload
```

### Running Tests

```bash
# All tests
pytest

# With coverage
pytest --cov=src --cov-report=html

# Specific test
pytest tests/unit/test_main.py -v
```

### Code Quality

```bash
# Format code
black src tests

# Check types
mypy src --strict

# Lint
flake8 src

# Security scan
bandit -r src
```

[Full Development Guide →](./DEVELOPMENT-GUIDE.md)

---

## Phases & Roadmap

### Timeline

```
Phase 1: Foundation       (22 days)  ✅ In Progress
Phase 2: Gateway         (25 days)  ⏳ Q3 2026
Phase 3: Detection       (42 days)  ⏳ Q3/Q4 2026
Phase 4: PII Detection   (25 days)  ⏳ Q4 2026
Phase 5: Governance      (22 days)  ⏳ Q1 2027
Phase 6: Agent Security  (20 days)  ⏳ Q1 2027
Phase 7: Output Filter   (28 days)  ⏳ Q2 2027
Phase 8: RAG Security    (25 days)  ⏳ Q2 2027
Phase 9: Red Team        (33 days)  ⏳ Q2/Q3 2027
────────────────────────────────────
Total: ~242 days (~12 months)
```

### Phase Descriptions

**Phase 1: Foundation** (Current)
- Core FastAPI application
- PostgreSQL setup with Alembic migrations
- Docker containerization
- GitHub Actions CI/CD pipeline
- Pre-commit hooks for code quality
- Test framework with >85% coverage

**Phase 2: Gateway** (Q3 2026)
- API authentication (API keys + OAuth2)
- Rate limiting
- Token counting
- Request/response logging
- Session management
- Metrics & monitoring dashboard

**Phase 3: Detection** (Q3/Q4 2026)
- Rule-based prompt injection detection
- ML classifier for attack types
- LLM-as-a-judge evaluation
- Risk scoring engine
- Attack simulator
- 1000+ benchmark dataset

**Phase 4-9:** [See Full Roadmap](./docs/ROADMAP.md)

---

## Project Structure

```
sentinel-ai/
├── src/                    # Source code
│   ├── main.py            # FastAPI app factory
│   ├── config.py          # Configuration
│   ├── models/            # Database models & schemas
│   ├── api/               # API endpoints
│   ├── services/          # Business logic
│   └── utils/             # Utilities
├── tests/                 # Test suite
├── alembic/              # Database migrations
├── docs/                 # Documentation
├── .github/workflows/    # CI/CD pipelines
├── Dockerfile            # Production image
├── docker-compose.yml    # Development stack
├── pyproject.toml        # Dependencies
└── README.md             # This file
```

---

## API Documentation

### Health Check

```bash
GET /health
```

Response:
```json
{
  "status": "healthy",
  "service": "sentinel-ai-gateway",
  "version": "0.1.0",
  "timestamp": "2026-05-22T10:30:00Z"
}
```

### Process Request (Phase 2+)

```bash
POST /api/v1/requests
Content-Type: application/json
Authorization: Bearer {api_key}

{
  "prompt": "Your AI request here",
  "user_id": "user-123"
}
```

Response:
```json
{
  "request_id": "req-abc123",
  "status": "allowed",
  "risk_score": 0.15,
  "processing_time_ms": 45,
  "timestamp": "2026-05-22T10:30:00Z"
}
```

[Full API Reference →](./docs/API.md)

---

## Configuration

### Environment Variables

Key variables in `.env`:

```bash
# Environment
ENVIRONMENT=development
LOG_LEVEL=info

# Database
DATABASE_URL=postgresql://user:pass@localhost/sentinel

# API
API_PORT=8000
SECRET_KEY=your-secret-key-here

# Feature Flags
FEATURE_INJECTION_DETECTION=true
FEATURE_PII_DETECTION=false
FEATURE_GOVERNANCE=false
```

[Full Configuration Guide →](./docs/CONFIG.md)

---

## Monitoring & Observability

### Logs

Structured JSON logs are stored in PostgreSQL and can be queried:

```bash
# View logs in container
docker-compose logs api

# Query logs in database
docker-compose exec db psql -U sentinel -c "SELECT * FROM audit_logs LIMIT 10;"
```

### Metrics

Prometheus metrics available at:
- `http://localhost:8000/api/metrics`

### Tracing

OpenTelemetry traces exported to Jaeger (when enabled):
- `http://localhost:16686` (Jaeger UI)

---

## Security

### API Key Authentication

Generate API keys for users:

```bash
# In application
api_key = generate_api_key(user_id)  # Returns: sk_prod_abc123xyz...
```

Store hashed key in database. Never expose in logs or URLs.

### TLS/HTTPS

Production deployments must use TLS 1.3+. Kubernetes ingress handles SSL termination.

### Data Protection

- Passwords: bcrypt hashing
- Secrets: Environment variables (Kubernetes secrets)
- Audit logs: Immutable, encrypted at rest
- PII: Redacted in logs, masked in responses

[Full Security Policy →](./docs/SECURITY.md)

---

## Contributing

We welcome contributions! See [CONTRIBUTING.md](./CONTRIBUTING.md) for details.

### Code of Conduct

This project adheres to the Contributor Covenant. See [CODE_OF_CONDUCT.md](./CODE_OF_CONDUCT.md).

### Development

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Make your changes
4. Add tests
5. Run code quality checks (`black`, `mypy`, `pytest`)
6. Commit changes (`git commit -m 'feat: add amazing feature'`)
7. Push to branch (`git push origin feature/amazing-feature`)
8. Open Pull Request

[Full Development Guide →](./DEVELOPMENT-GUIDE.md)

---

## Support

- 📧 Email: support@sentinel-ai.io
- 🐛 Issues: [GitHub Issues](https://github.com/sentinel-ai/sentinel-ai/issues)
- 💬 Discussions: [GitHub Discussions](https://github.com/sentinel-ai/sentinel-ai/discussions)
- 📚 Documentation: [docs/](./docs/)

---

## Roadmap

See [Phase & Roadmap](./docs/ROADMAP.md) for detailed implementation timeline.

**Current Focus:** Phase 1 Foundation
**Next:** Phase 2 Gateway (Q3 2026)

---

## License

This project is licensed under the Apache License 2.0 - see [LICENSE](./LICENSE) file for details.

---

## Citation

If you use SentinelAI in your research, please cite:

```bibtex
@software{sentinel-ai,
  author = {SentinelAI Team},
  title = {SentinelAI: Enterprise AI Security & Governance Platform},
  year = {2026},
  url = {https://github.com/sentinel-ai/sentinel-ai}
}
```

---

## Acknowledgments

Built with:
- [FastAPI](https://fastapi.tiangolo.com/)
- [SQLAlchemy](https://www.sqlalchemy.org/)
- [Pydantic](https://docs.pydantic.dev/)
- [PostgreSQL](https://www.postgresql.org/)
- [Redis](https://redis.io/)

---

**Latest Update:** May 22, 2026 | **Status:** Phase 1 Foundation
