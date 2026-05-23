"""
Phase 2: Gateway Tests

Tests for:
- Rate limiting (requests, tokens, costs)
- Token counting (estimation accuracy)
- Metrics collection and aggregation
- Session management
"""

import pytest
from datetime import datetime, timezone
from rate_limiter import RateLimiter, LimitStrategy, RateLimit
from token_counter import TokenCounter, TokenEstimate
from metrics_service import MetricsService, RequestMetric


# ============================================================================
# Rate Limiter Tests
# ============================================================================


class TestRateLimiter:
    """Test rate limiter functionality."""

    @pytest.fixture
    def limiter(self):
        """Create rate limiter instance."""
        return RateLimiter()

    def test_request_limit_basic(self, limiter):
        """Test basic request rate limiting."""
        user_id = "user-123"

        # First request should succeed
        status = limiter.check_limit(user_id, LimitStrategy.REQUESTS_PER_MINUTE, 1)
        assert not status.is_limited
        assert status.remaining > 0

        # Record it
        limiter.record(user_id, LimitStrategy.REQUESTS_PER_MINUTE, 1)
        assert status.current < limiter.default_limits[
            LimitStrategy.REQUESTS_PER_MINUTE
        ].limit

    def test_rate_limit_exceeded(self, limiter):
        """Test that rate limit is enforced."""
        user_id = "user-123"
        limit = RateLimit(LimitStrategy.REQUESTS_PER_MINUTE, limit=5, window_seconds=60)

        # Fill up the limit
        for i in range(5):
            limiter.record(user_id, LimitStrategy.REQUESTS_PER_MINUTE, 1, limit)

        # Next request should be limited
        status = limiter.check_limit(user_id, LimitStrategy.REQUESTS_PER_MINUTE, 1, limit)
        assert status.is_limited
        assert status.remaining == 0
        assert status.retry_after_seconds > 0

    def test_warning_threshold(self, limiter):
        """Test soft limit warning threshold."""
        user_id = "user-123"
        limit = RateLimit(LimitStrategy.REQUESTS_PER_MINUTE, limit=10, window_seconds=60)

        # Record 8/10 (exceeds 80% threshold)
        for i in range(8):
            limiter.record(user_id, LimitStrategy.REQUESTS_PER_MINUTE, 1, limit)

        status = limiter.check_limit(user_id, LimitStrategy.REQUESTS_PER_MINUTE, 1, limit)
        assert status.warning_threshold_exceeded
        assert not status.is_limited  # But not actually limited yet

    def test_multiple_strategies(self, limiter):
        """Test checking multiple limit strategies."""
        user_id = "user-123"
        results = limiter.check_all_limits(user_id, "api-key-123", "gpt-4", 500)

        assert len(results) == 3  # Requests, tokens, cost
        assert LimitStrategy.REQUESTS_PER_MINUTE in results
        assert LimitStrategy.TOKENS_PER_HOUR in results
        assert LimitStrategy.COST_PER_DAY in results

    def test_model_cost_calculation(self, limiter):
        """Test cost calculation for different models."""
        cost_gpt4 = limiter.get_cost("gpt-4", 1000)
        cost_gpt35 = limiter.get_cost("gpt-3.5-turbo", 1000)

        # GPT-4 should be more expensive
        assert cost_gpt4 > cost_gpt35

    def test_reset_user_limits(self, limiter):
        """Test resetting user limits."""
        user_id = "user-123"

        # Record some usage
        limiter.record(user_id, LimitStrategy.REQUESTS_PER_MINUTE, 5)

        # Verify it's recorded
        status = limiter.check_limit(user_id, LimitStrategy.REQUESTS_PER_MINUTE)
        assert status.current == 5

        # Reset
        limiter.reset_user(user_id)

        # Should be cleared
        status = limiter.check_limit(user_id, LimitStrategy.REQUESTS_PER_MINUTE)
        assert status.current == 0


# ============================================================================
# Token Counter Tests
# ============================================================================


class TestTokenCounter:
    """Test token counting functionality."""

    @pytest.fixture
    def counter(self):
        """Create token counter instance."""
        return TokenCounter()

    def test_count_tokens_by_character(self, counter):
        """Test character-based token counting."""
        text = "Hello, world! This is a test."
        tokens = counter.count_tokens(text, method="character")

        assert tokens > 0
        # ~4 chars per token, so should be ~8-10 tokens
        assert 5 < tokens < 15

    def test_count_tokens_by_word(self, counter):
        """Test word-based token counting."""
        text = "One two three four five six seven eight"
        tokens = counter.count_tokens(text, method="word")

        assert tokens > 0
        assert 5 < tokens < 15

    def test_estimate_prompt_tokens(self, counter):
        """Test prompt token estimation."""
        prompt = "What is machine learning?"
        system = "You are a helpful AI assistant."

        tokens = counter.estimate_prompt_tokens(prompt, system_prompt=system)
        assert tokens > 0

    def test_estimate_response_tokens(self, counter):
        """Test response token estimation."""
        # GPT-4 typically uses 65% of max_tokens
        response_tokens = counter.estimate_response_tokens("gpt-4", max_tokens=1000)
        assert 600 < response_tokens < 700

    def test_estimate_total_with_confidence(self, counter):
        """Test total estimation with confidence score."""
        estimate = counter.estimate_total(
            "What is the meaning of life?",
            model="gpt-4",
            max_tokens=500,
        )

        assert isinstance(estimate, TokenEstimate)
        assert estimate.prompt_tokens > 0
        assert estimate.estimated_response_tokens > 0
        assert estimate.total_estimated_tokens > estimate.prompt_tokens
        assert 0 < estimate.confidence <= 1.0

    def test_confidence_increases_with_text_length(self, counter):
        """Test that confidence increases with longer text."""
        short = counter.estimate_total("Hi", model="gpt-4")
        long = counter.estimate_total(
            "This is a much longer text that goes on and on " * 10,
            model="gpt-4",
        )

        assert long.confidence > short.confidence

    def test_cost_estimation(self, counter):
        """Test cost estimation."""
        cost = counter.estimate_cost(1000, "gpt-4")
        assert cost > 0
        assert cost < 1.0  # 1000 tokens shouldn't cost $1

    def test_register_custom_model(self, counter):
        """Test registering custom model."""
        counter.register_model(
            "custom-model",
            tokens_per_char=0.2,
            tokens_per_word=1.2,
            response_ratio=0.50,
        )

        estimate = counter.estimate_total(
            "Test prompt",
            model="custom-model",
            max_tokens=100,
        )
        assert estimate.total_estimated_tokens > 0

    def test_stats_tracking(self, counter):
        """Test statistics tracking."""
        counter.estimate_total("Prompt 1", model="gpt-4")
        counter.estimate_total("Prompt 2", model="claude-opus")
        counter.estimate_total("Prompt 3", model="gpt-4")

        stats = counter.get_stats()
        assert stats["total_prompts_counted"] == 3
        assert stats["total_tokens_estimated"] > 0
        assert "gpt-4" in stats["models_used"]


# ============================================================================
# Metrics Service Tests
# ============================================================================


class TestMetricsService:
    """Test metrics collection and aggregation."""

    @pytest.fixture
    def service(self):
        """Create metrics service instance."""
        return MetricsService()

    def test_record_metric(self, service):
        """Test recording a single metric."""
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
            cost=0.01,
        )

        service.record(metric)
        assert len(service.requests) == 1

    def test_get_window_metrics_empty(self, service):
        """Test metrics when no data."""
        metrics = service.get_window_metrics(60)

        assert metrics.total_requests == 0
        assert metrics.success_rate == 0.0
        assert metrics.avg_latency_ms == 0.0

    def test_get_window_metrics_single(self, service):
        """Test metrics with single request."""
        metric = RequestMetric(
            timestamp=datetime.now(timezone.utc),
            user_id="user-123",
            api_key="key-123",
            model="gpt-4",
            prompt_tokens=100,
            response_tokens=50,
            total_tokens=150,
            latency_ms=100.0,
            status="allowed",
            cost=0.01,
        )

        service.record(metric)
        metrics = service.get_window_metrics(60)

        assert metrics.total_requests == 1
        assert metrics.requests_allowed == 1
        assert metrics.total_tokens == 150
        assert metrics.avg_latency_ms == 100.0

    def test_percentile_calculations(self, service):
        """Test latency percentile calculations."""
        # Record multiple metrics with varying latencies
        for latency in [10, 20, 30, 40, 50, 60, 70, 80, 90, 100]:
            metric = RequestMetric(
                timestamp=datetime.now(timezone.utc),
                user_id="user-123",
                api_key="key-123",
                model="gpt-4",
                prompt_tokens=100,
                response_tokens=50,
                total_tokens=150,
                latency_ms=float(latency),
                status="allowed",
            )
            service.record(metric)

        metrics = service.get_window_metrics(60)

        assert metrics.p50_latency_ms > 0
        assert metrics.p95_latency_ms > metrics.p50_latency_ms
        assert metrics.p99_latency_ms >= metrics.p95_latency_ms
        assert metrics.max_latency_ms == 100.0

    def test_error_tracking(self, service):
        """Test error type tracking."""
        for i in range(3):
            metric = RequestMetric(
                timestamp=datetime.now(timezone.utc),
                user_id="user-123",
                api_key="key-123",
                model="gpt-4",
                prompt_tokens=100,
                response_tokens=0,
                total_tokens=100,
                latency_ms=100.0,
                status="error",
                error="RateLimitError",
            )
            service.record(metric)

        metric = RequestMetric(
            timestamp=datetime.now(timezone.utc),
            user_id="user-124",
            api_key="key-124",
            model="gpt-4",
            prompt_tokens=100,
            response_tokens=0,
            total_tokens=100,
            latency_ms=100.0,
            status="error",
            error="TimeoutError",
        )
        service.record(metric)

        metrics = service.get_window_metrics(60)
        assert metrics.requests_errored == 4
        assert len(metrics.top_errors) > 0
        assert metrics.top_errors[0][0] == "RateLimitError"

    def test_model_distribution(self, service):
        """Test tracking model usage distribution."""
        models = ["gpt-4", "gpt-3.5-turbo", "gpt-4", "claude-opus"]

        for model in models:
            metric = RequestMetric(
                timestamp=datetime.now(timezone.utc),
                user_id="user-123",
                api_key="key-123",
                model=model,
                prompt_tokens=100,
                response_tokens=50,
                total_tokens=150,
                latency_ms=100.0,
                status="allowed",
            )
            service.record(metric)

        metrics = service.get_window_metrics(60)
        assert metrics.models["gpt-4"] == 2
        assert metrics.models["gpt-3.5-turbo"] == 1
        assert metrics.models["claude-opus"] == 1

    def test_get_metrics_by_user(self, service):
        """Test user-specific metrics."""
        # Record metrics for different users
        for user_id in ["user-1", "user-2"]:
            for i in range(3):
                metric = RequestMetric(
                    timestamp=datetime.now(timezone.utc),
                    user_id=user_id,
                    api_key=f"key-{user_id}",
                    model="gpt-4",
                    prompt_tokens=100,
                    response_tokens=50,
                    total_tokens=150,
                    latency_ms=100.0,
                    status="allowed",
                    cost=0.01,
                )
                service.record(metric)

        user_metrics = service.get_metrics_by_user("user-1", 3600)
        assert user_metrics["requests"] == 3
        assert user_metrics["total_tokens"] == 450

    def test_rate_limit_event_tracking(self, service):
        """Test rate limit event counter."""
        assert service.rate_limit_events == 0

        service.record_rate_limit_event()
        service.record_rate_limit_event()

        assert service.rate_limit_events == 2

    def test_reset_metrics(self, service):
        """Test resetting metrics."""
        metric = RequestMetric(
            timestamp=datetime.now(timezone.utc),
            user_id="user-123",
            api_key="key-123",
            model="gpt-4",
            prompt_tokens=100,
            response_tokens=50,
            total_tokens=150,
            latency_ms=100.0,
            status="allowed",
        )
        service.record(metric)

        assert len(service.requests) > 0

        service.reset()
        assert len(service.requests) == 0
        assert len(service.error_counter) == 0


# ============================================================================
# Integration Tests
# ============================================================================


class TestGatewayIntegration:
    """Integration tests for Phase 2 gateway features."""

    def test_rate_limit_with_token_counting(self):
        """Test rate limiter and token counter working together."""
        limiter = RateLimiter()
        counter = TokenCounter()

        prompt = "What is machine learning?" * 10
        estimate = counter.estimate_total(prompt, model="gpt-4")

        # Record tokens in rate limiter
        status = limiter.record("user-123", LimitStrategy.TOKENS_PER_HOUR,
                               estimate.total_estimated_tokens)

        assert not status.is_limited
        assert status.current == estimate.total_estimated_tokens

    def test_full_request_lifecycle(self):
        """Test complete request flow with all Phase 2 components."""
        limiter = RateLimiter()
        counter = TokenCounter()
        metrics = MetricsService()

        # 1. Check rate limits
        limits = limiter.check_all_limits("user-123", "key-123", "gpt-4", 100)
        assert not any(l.is_limited for l in limits.values())

        # 2. Estimate tokens
        estimate = counter.estimate_total("Hello", model="gpt-4")
        assert estimate.total_estimated_tokens > 0

        # 3. Record metrics
        metric = RequestMetric(
            timestamp=datetime.now(timezone.utc),
            user_id="user-123",
            api_key="key-123",
            model="gpt-4",
            prompt_tokens=estimate.prompt_tokens,
            response_tokens=estimate.estimated_response_tokens,
            total_tokens=estimate.total_estimated_tokens,
            latency_ms=50.0,
            status="allowed",
            cost=0.001,
        )
        metrics.record(metric)

        # 4. Verify metrics collected
        agg = metrics.get_window_metrics(60)
        assert agg.total_requests == 1
        assert agg.total_tokens == estimate.total_estimated_tokens
