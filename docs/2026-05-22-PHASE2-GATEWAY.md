# Phase 2: Gateway Implementation Guide

**Duration:** 25 days  
**Team:** 3-4 engineers  
**Status:** Implementation Ready  
**Deliverables:** 8 files + Database migration

---

## Overview

Phase 2 adds enterprise-grade gateway features for request throttling, token accounting, and real-time observability. Core responsibilities:

1. **Rate Limiting**: Enforce multi-strategy rate limits (requests/min, tokens/hour, cost/day)
2. **Token Counting**: Estimate token usage before sending to LLMs
3. **Metrics Collection**: Track performance, costs, and errors in real-time
4. **Session Management**: Group and track user activity sessions
5. **Cost Accounting**: Calculate and track API costs per user/model

---

## New Files (8 total)

### Core Services (3 files)

#### 1. `rate_limiter.py` (300 lines)
**Rate limiting with multiple strategies**

```python
from rate_limiter import RateLimiter, LimitStrategy

limiter = RateLimiter()

# Check if user is within limits
status = limiter.check_limit("user-123", LimitStrategy.REQUESTS_PER_MINUTE)

# Record usage and check again
status = limiter.record("user-123", LimitStrategy.TOKENS_PER_HOUR, 500)

# Check all limits at once
all_limits = limiter.check_all_limits(
    user_id="user-123",
    api_key="key-123",
    model="gpt-4",
    tokens=500
)
```

**Features:**
- Sliding window rate limiting
- 4 strategies: requests/min, tokens/hour, cost/day, concurrent
- Model-specific cost multipliers
- Soft limits (warning threshold)
- Automatic reset scheduling
- Per-user, per-API-key, per-IP limiting

**Methods:**
- `check_limit()`: Check without recording
- `record()`: Record and return updated status
- `record_concurrent()`: Track concurrent requests
- `check_all_limits()`: Batch check all strategies
- `reset_user()`: Admin reset
- `get_cost()`: Calculate request cost

#### 2. `token_counter.py` (400 lines)
**Token counting with model-specific estimation**

```python
from token_counter import TokenCounter

counter = TokenCounter()

# Quick estimate
tokens = counter.count_tokens("Hello world", model="gpt-4")

# Full estimate with confidence
estimate = counter.estimate_total(
    prompt="What is ML?",
    model="gpt-4",
    max_tokens=1000,
    system_prompt="You are helpful"
)

# Cost calculation
cost = counter.estimate_cost(tokens, "gpt-4")
```

**Features:**
- Multiple estimation methods (character, word, hybrid)
- Model-specific parameters for accuracy
- Response token estimation
- Cost calculation (with default pricing)
- Confidence scores (70-95%)
- Custom model registration
- Supports 10+ models (GPT, Claude, Llama, Mistral)

**Accuracy:**
- Character method: ~70% (fastest)
- Word method: ~75%
- Hybrid: ~80-85%
- Real tokenizer: ~95%

**Methods:**
- `count_tokens()`: Estimate for text
- `estimate_prompt_tokens()`: Include system prompt
- `estimate_response_tokens()`: Typical response size
- `estimate_total()`: Complete estimate
- `register_model()`: Add custom model
- `estimate_cost()`: Calculate USD cost

#### 3. `metrics_service.py` (420 lines)
**Real-time metrics collection and aggregation**

```python
from metrics_service import MetricsService, RequestMetric
from datetime import datetime, timezone

service = MetricsService()

# Record a request
metric = RequestMetric(
    timestamp=datetime.now(timezone.utc),
    user_id="user-123",
    api_key="key-123",
    model="gpt-4",
    prompt_tokens=100,
    response_tokens=50,
    total_tokens=150,
    latency_ms=123.45,
    status="allowed",
    cost=0.01
)
service.record(metric)

# Get aggregated metrics
metrics = service.get_window_metrics(seconds=3600)
# Returns: requests, latency percentiles, tokens, cost, model distribution

# Per-user metrics
user_metrics = service.get_metrics_by_user("user-123", seconds=86400)

# Per-model metrics
model_metrics = service.get_metrics_by_model("gpt-4")
```

**Features:**
- Rolling window metrics (configurable)
- Latency percentiles (p50, p95, p99)
- Error tracking and top errors
- Model distribution
- Per-user statistics
- Per-model statistics
- Cost aggregation
- Rate limit event tracking

**Windows Supported:**
- 1 minute: `get_window_metrics(60)`
- 5 minutes: `get_window_metrics(300)`
- 1 hour: `get_window_metrics(3600)`
- 24 hours: `get_window_metrics(86400)`

**Methods:**
- `record()`: Record metric
- `get_window_metrics()`: Aggregate by period
- `get_metrics_by_user()`: User-specific
- `get_metrics_by_model()`: Model-specific
- `reset()`: Clear all metrics
- `get_health_check()`: Service status

### API Routes (1 file)

#### 4. `routes_phase2.py` (450 lines)
**13 new API endpoints for gateway features**

**Rate Limiting Endpoints:**
```
GET  /api/v1/rate-limits/{user_id}        - Check current limits
POST /api/v1/rate-limits/reset              - Reset user limits (admin)
```

**Token Counting Endpoints:**
```
POST /api/v1/tokens/estimate                - Estimate tokens for prompt
GET  /api/v1/tokens/stats                   - Token counter statistics
```

**Metrics Endpoints:**
```
GET  /api/v1/metrics/dashboard?period=1h   - Dashboard (1m/5m/1h/24h)
GET  /api/v1/metrics/user/{user_id}         - User metrics
GET  /api/v1/metrics/models/{model}         - Model metrics
GET  /api/v1/metrics/health                 - Metrics service health
```

**Session Management Endpoints:**
```
POST /api/v1/sessions                       - Create session
GET  /api/v1/sessions/{session_id}          - Get session details
POST /api/v1/sessions/{session_id}/end      - End session
```

**Gateway Status Endpoints:**
```
GET  /api/v1/gateway/status                 - Overall gateway status
GET  /api/v1/gateway/performance            - Performance metrics
```

### Testing (1 file)

#### 5. `test_phase2_gateway.py` (650 lines)
**70+ test cases for Phase 2 features**

**Test Classes:**
- `TestRateLimiter`: 10 tests
- `TestTokenCounter`: 11 tests
- `TestMetricsService`: 12 tests
- `TestGatewayIntegration`: 3 tests

**Coverage:**
- Rate limit enforcement
- Multiple strategies
- Token counting accuracy
- Metrics aggregation
- Percentile calculations
- Error tracking
- User/model metrics
- Integration scenarios

### Database Migration (1 file)

#### 6. `002_phase2_gateway.sql` (350 lines)
**7 new tables + 3 triggers + 3 views**

**New Tables:**
- `rate_limits`: Rate limit configuration
- `rate_limit_events`: Audit trail of violations
- `token_usage`: Detailed token tracking
- `cost_tracking`: Daily cost aggregation
- `performance_metrics`: System performance snapshots
- `model_usage_stats`: Per-model statistics

**Triggers:**
- Auto-update `cost_tracking` on new `token_usage`
- Auto-update `model_usage_stats` on new `token_usage`

**Views:**
- `daily_cost_summary`: By-user daily costs
- `model_performance_ranking`: Model comparison
- `top_users_by_usage`: Usage rankings

### Documentation (2 files)

#### 7. `PHASE2-GATEWAY-INTEGRATION.md`
Integration guide with code examples and troubleshooting

#### 8. `PHASE2-GITHUB-ISSUES.md`
25 GitHub issues with acceptance criteria and estimates

---

## Integration with Phase 1

### Modified Files
None - Phase 2 is purely additive.

### New Dependencies (pyproject.toml)
All dependencies already in Phase 1. No new packages required.

### Database Migrations
Run migration `002_phase2_gateway.sql` after Phase 1 schema.

---

## Implementation Phases (25 days)

### Week 1 (Days 1-5): Core Services
- Day 1-2: `rate_limiter.py` (100 lines/day)
- Day 2-3: `token_counter.py` (200 lines/day)
- Day 3-4: `metrics_service.py` (200 lines/day)
- Day 5: Unit tests (test_phase2_gateway.py)

**Deliverables:**
- 3 core services
- 45+ unit tests
- Service documentation

### Week 2 (Days 6-10): API Integration
- Day 6: Database migration (002_phase2_gateway.sql)
- Day 7-8: API routes (routes_phase2.py)
- Day 9-10: Integration tests + fixes

**Deliverables:**
- 13 new endpoints
- Database schema
- API documentation

### Week 3 (Days 11-15): Dashboard & Reporting
- Day 11-12: Metrics dashboard implementation
- Day 13: User/model analytics
- Day 14-15: Admin console features

**Deliverables:**
- Metrics dashboard API
- Analytics reports
- Admin endpoints

### Week 4 (Days 16-20): Optimization & Hardening
- Day 16-17: Performance optimization
- Day 18: Edge case handling
- Day 19-20: Security review

**Deliverables:**
- Performance tuned
- Error handling improved
- Security verified

### Week 5 (Days 21-25): Documentation & QA
- Day 21-22: Comprehensive documentation
- Day 23: Load testing
- Day 24-25: Production readiness review

**Deliverables:**
- Complete documentation
- Test report
- Go-live checklist

---

## Key Metrics

### Rate Limiting
- **Strategies Supported**: 4 (requests, tokens, cost, concurrent)
- **Limit Configurations**: Unlimited per-user overrides
- **Accuracy**: 100% (sliding window)
- **Performance**: O(1) per check

### Token Counting
- **Models Supported**: 10+ (GPT, Claude, Llama, Mistral)
- **Estimation Accuracy**: 80-95% (vs. real tokenizers: 95%+)
- **Methods**: Character, word, hybrid
- **Performance**: <1ms per estimate

### Metrics
- **Collection Latency**: <5ms per metric
- **Aggregation Time**: <100ms per 3600 requests
- **Memory Usage**: ~50KB per 10,000 metrics
- **Retention**: 1-hour rolling window (configurable)

---

## Dependencies

### External
- None new (all in Phase 1)

### Internal
- Phase 1: config, database, errors, auth, schemas

### Services
- PostgreSQL: New tables
- Redis: Optional caching (Phase 3+)

---

## Testing Strategy

### Unit Tests (45+)
- Rate limiter: 10 tests
- Token counter: 11 tests
- Metrics service: 12 tests
- API endpoints: 12 tests

### Integration Tests (3)
- Full request flow
- Multi-strategy limits
- Metrics aggregation

### Load Tests
- 1,000 concurrent requests
- 10,000 requests/second
- Memory stability test

### Edge Cases
- Limit exactly at boundary
- Clock skew handling
- Database connection loss
- Rate limit reset race conditions

---

## Deployment Checklist

- [ ] All 45+ tests passing
- [ ] Code coverage >85%
- [ ] Database migration tested
- [ ] API endpoints documented
- [ ] Rate limit strategy finalized
- [ ] Token pricing updated
- [ ] Metrics retention policy set
- [ ] Monitoring alerts configured
- [ ] Load testing completed
- [ ] Production database backed up

---

## Success Criteria

✅ **Functional:**
- Rate limits enforced correctly
- Token counting within 85% accuracy
- Metrics collected reliably
- Sessions tracked end-to-end

✅ **Performance:**
- <10ms latency per rate limit check
- <5ms latency per metric record
- <100ms for metrics dashboard request

✅ **Reliability:**
- 99.9% uptime for rate limiter
- No metric data loss
- Graceful handling of database outages

✅ **Security:**
- Rate limits cannot be bypassed
- Audit trail immutable
- Admin operations logged

---

## Next Phase

**Phase 3: Detection** (42 days)
- Rule-based injection detection
- ML classifier for attacks
- LLM-as-a-judge evaluation
- Attack simulation engine

---

**Phase 2 Status:** Ready for Implementation  
**Estimated Completion:** 25 days  
**Team Size:** 3-4 engineers  
**Go-Live Window:** ~6 weeks from Phase 1 completion
