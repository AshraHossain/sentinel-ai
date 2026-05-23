"""
Metrics Service
Phase 2: Gateway

Collects, aggregates, and reports system metrics for:
- Request volume and latency
- Token usage and costs
- Error rates and types
- Model usage distribution
- Rate limit events
"""

from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from collections import defaultdict, deque
import statistics
import logging

logger = logging.getLogger(__name__)


@dataclass
class RequestMetric:
    """Individual request metric."""
    timestamp: datetime
    user_id: str
    api_key: str
    model: str
    prompt_tokens: int
    response_tokens: int
    total_tokens: int
    latency_ms: float
    status: str  # "allowed", "blocked", "flagged", "error"
    risk_score: Optional[float] = None
    cost: float = 0.0
    error: Optional[str] = None


@dataclass
class AggregatedMetrics:
    """Aggregated metrics snapshot."""
    timestamp: datetime
    period_seconds: int
    total_requests: int
    requests_allowed: int
    requests_blocked: int
    requests_flagged: int
    requests_errored: int
    success_rate: float
    avg_latency_ms: float
    p50_latency_ms: float
    p95_latency_ms: float
    p99_latency_ms: float
    min_latency_ms: float
    max_latency_ms: float
    total_tokens: int
    avg_tokens_per_request: float
    total_cost: float
    models: Dict[str, int] = field(default_factory=dict)  # model -> count
    top_errors: List[Tuple[str, int]] = field(default_factory=list)
    rate_limit_events: int = 0


class MetricsService:
    """
    Collects and aggregates real-time metrics.

    Features:
    - Rolling window metrics (1min, 5min, 1hr, 24hr)
    - Percentile calculations (p50, p95, p99)
    - Error tracking and top error reporting
    - Per-model statistics
    - Cost tracking
    """

    def __init__(self, window_size: int = 3600):  # 1 hour window
        """
        Initialize metrics service.

        Args:
            window_size: Time window in seconds for keeping metrics
        """
        self.window_size = window_size

        # Deques for rolling window (max size = window_size)
        self.requests: deque = deque(maxlen=10000)
        self.error_counter: Dict[str, int] = defaultdict(int)
        self.model_counter: Dict[str, int] = defaultdict(int)
        self.rate_limit_events = 0

        # Periodic snapshots
        self.snapshots: Dict[str, AggregatedMetrics] = {}

    def record(self, metric: RequestMetric) -> None:
        """
        Record a request metric.

        Args:
            metric: RequestMetric to record
        """
        self.requests.append(metric)

        # Track error types
        if metric.status == "error" and metric.error:
            self.error_counter[metric.error] += 1

        # Track model usage
        self.model_counter[metric.model] += 1

        logger.debug(
            f"Metric recorded: {metric.user_id} - {metric.model} - "
            f"{metric.total_tokens} tokens - {metric.latency_ms:.2f}ms"
        )

    def record_rate_limit_event(self) -> None:
        """Record a rate limit event."""
        self.rate_limit_events += 1

    def get_window_metrics(
        self,
        seconds: int = 60,
    ) -> AggregatedMetrics:
        """
        Get aggregated metrics for time window.

        Args:
            seconds: Window size in seconds (60, 300, 3600, 86400)

        Returns:
            AggregatedMetrics for the period
        """
        now = datetime.now(timezone.utc)
        cutoff = now - timedelta(seconds=seconds)

        # Filter metrics in window
        window_metrics = [
            m for m in self.requests
            if m.timestamp >= cutoff
        ]

        if not window_metrics:
            return AggregatedMetrics(
                timestamp=now,
                period_seconds=seconds,
                total_requests=0,
                requests_allowed=0,
                requests_blocked=0,
                requests_flagged=0,
                requests_errored=0,
                success_rate=0.0,
                avg_latency_ms=0.0,
                p50_latency_ms=0.0,
                p95_latency_ms=0.0,
                p99_latency_ms=0.0,
                min_latency_ms=0.0,
                max_latency_ms=0.0,
                total_tokens=0,
                avg_tokens_per_request=0.0,
                total_cost=0.0,
            )

        # Calculate counts by status
        allowed = sum(1 for m in window_metrics if m.status == "allowed")
        blocked = sum(1 for m in window_metrics if m.status == "blocked")
        flagged = sum(1 for m in window_metrics if m.status == "flagged")
        errored = sum(1 for m in window_metrics if m.status == "error")
        total = len(window_metrics)
        success_rate = (total - errored) / total if total > 0 else 0.0

        # Calculate latency percentiles
        latencies = [m.latency_ms for m in window_metrics]
        latencies_sorted = sorted(latencies)
        avg_latency = statistics.mean(latencies)
        p50 = statistics.median(latencies)
        p95 = latencies_sorted[int(len(latencies) * 0.95)] if latencies else 0
        p99 = latencies_sorted[int(len(latencies) * 0.99)] if latencies else 0
        min_latency = min(latencies) if latencies else 0
        max_latency = max(latencies) if latencies else 0

        # Calculate token metrics
        total_tokens = sum(m.total_tokens for m in window_metrics)
        avg_tokens = total_tokens / total if total > 0 else 0

        # Calculate cost
        total_cost = sum(m.cost for m in window_metrics)

        # Model distribution
        models = {}
        for metric in window_metrics:
            models[metric.model] = models.get(metric.model, 0) + 1

        # Top errors
        top_errors = [
            (error, count)
            for error, count in sorted(
                self.error_counter.items(),
                key=lambda x: x[1],
                reverse=True
            )[:5]
        ]

        return AggregatedMetrics(
            timestamp=now,
            period_seconds=seconds,
            total_requests=total,
            requests_allowed=allowed,
            requests_blocked=blocked,
            requests_flagged=flagged,
            requests_errored=errored,
            success_rate=round(success_rate * 100, 2),
            avg_latency_ms=round(avg_latency, 2),
            p50_latency_ms=round(p50, 2),
            p95_latency_ms=round(p95, 2),
            p99_latency_ms=round(p99, 2),
            min_latency_ms=round(min_latency, 2),
            max_latency_ms=round(max_latency, 2),
            total_tokens=total_tokens,
            avg_tokens_per_request=round(avg_tokens, 0),
            total_cost=round(total_cost, 4),
            models=models,
            top_errors=top_errors,
            rate_limit_events=self.rate_limit_events,
        )

    def get_metrics_by_user(
        self,
        user_id: str,
        seconds: int = 3600,
    ) -> Dict:
        """
        Get metrics for a specific user.

        Args:
            user_id: User identifier
            seconds: Window size in seconds

        Returns:
            User-specific metrics
        """
        now = datetime.now(timezone.utc)
        cutoff = now - timedelta(seconds=seconds)

        user_metrics = [
            m for m in self.requests
            if m.user_id == user_id and m.timestamp >= cutoff
        ]

        if not user_metrics:
            return {
                "user_id": user_id,
                "requests": 0,
                "total_tokens": 0,
                "total_cost": 0.0,
                "success_rate": 0.0,
            }

        total_requests = len(user_metrics)
        total_tokens = sum(m.total_tokens for m in user_metrics)
        total_cost = sum(m.cost for m in user_metrics)
        errors = sum(1 for m in user_metrics if m.status == "error")
        success_rate = ((total_requests - errors) / total_requests * 100) if total_requests > 0 else 0

        # Model distribution
        models = defaultdict(int)
        for metric in user_metrics:
            models[metric.model] += 1

        return {
            "user_id": user_id,
            "requests": total_requests,
            "total_tokens": total_tokens,
            "total_cost": round(total_cost, 4),
            "success_rate": round(success_rate, 2),
            "avg_tokens_per_request": round(
                total_tokens / total_requests, 0
            ) if total_requests > 0 else 0,
            "models": dict(models),
            "errors": errors,
        }

    def get_metrics_by_model(
        self,
        model: str,
        seconds: int = 3600,
    ) -> Dict:
        """
        Get metrics for a specific model.

        Args:
            model: Model name
            seconds: Window size in seconds

        Returns:
            Model-specific metrics
        """
        now = datetime.now(timezone.utc)
        cutoff = now - timedelta(seconds=seconds)

        model_metrics = [
            m for m in self.requests
            if m.model == model and m.timestamp >= cutoff
        ]

        if not model_metrics:
            return {
                "model": model,
                "requests": 0,
                "total_tokens": 0,
                "avg_latency_ms": 0.0,
            }

        total_requests = len(model_metrics)
        total_tokens = sum(m.total_tokens for m in model_metrics)
        latencies = [m.latency_ms for m in model_metrics]
        avg_latency = statistics.mean(latencies) if latencies else 0

        return {
            "model": model,
            "requests": total_requests,
            "total_tokens": total_tokens,
            "avg_latency_ms": round(avg_latency, 2),
            "tokens_per_request": round(
                total_tokens / total_requests, 0
            ) if total_requests > 0 else 0,
        }

    def reset(self) -> None:
        """Reset all metrics."""
        self.requests.clear()
        self.error_counter.clear()
        self.model_counter.clear()
        self.rate_limit_events = 0
        logger.info("Metrics service reset")

    def get_health_check(self) -> Dict:
        """Get metrics service health status."""
        now = datetime.now(timezone.utc)
        recent = sum(
            1 for m in self.requests
            if m.timestamp >= (now - timedelta(minutes=5))
        )

        return {
            "status": "healthy" if len(self.requests) > 0 else "idle",
            "total_metrics_stored": len(self.requests),
            "recent_requests_5min": recent,
            "errors_tracked": len(self.error_counter),
            "models_tracked": len(self.model_counter),
            "rate_limit_events": self.rate_limit_events,
        }
