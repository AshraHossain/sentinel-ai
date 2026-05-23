"""
Rate Limiting Service
Phase 2: Gateway

Implements sliding window rate limiting with multiple strategies:
- Per-user limits (requests per minute, tokens per hour)
- Per-API-key limits
- Global system limits
- Cost-based limits (different models have different costs)
"""

import time
from datetime import datetime, timedelta, timezone
from typing import Optional, Dict, Tuple
from dataclasses import dataclass
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class LimitStrategy(str, Enum):
    """Rate limit strategy types."""
    REQUESTS_PER_MINUTE = "requests_per_minute"
    TOKENS_PER_HOUR = "tokens_per_hour"
    COST_PER_DAY = "cost_per_day"
    CONCURRENT_REQUESTS = "concurrent_requests"


@dataclass
class RateLimit:
    """Rate limit configuration."""
    strategy: LimitStrategy
    limit: int
    window_seconds: int
    soft_limit_threshold: float = 0.8  # 80% triggers warning

    @property
    def window_minutes(self) -> float:
        return self.window_seconds / 60

    @property
    def window_hours(self) -> float:
        return self.window_seconds / 3600


@dataclass
class RateLimitStatus:
    """Current rate limit status."""
    strategy: LimitStrategy
    limit: int
    current: int
    remaining: int
    reset_at: datetime
    seconds_until_reset: int
    is_limited: bool
    warning_threshold_exceeded: bool
    retry_after_seconds: Optional[int] = None


class RateLimiter:
    """
    Sliding window rate limiter using Redis-like in-memory store.

    Supports multiple strategies:
    - Request-based: X requests per minute
    - Token-based: X tokens per hour
    - Cost-based: X cost per day (weighted by model)
    - Concurrent: Max Y concurrent requests
    """

    def __init__(self):
        """Initialize rate limiter."""
        # In-memory store: {key: [(timestamp, value), ...]}
        self._store: Dict[str, list] = {}
        self._concurrent: Dict[str, int] = {}

        # Default limits
        self.default_limits = {
            LimitStrategy.REQUESTS_PER_MINUTE: RateLimit(
                strategy=LimitStrategy.REQUESTS_PER_MINUTE,
                limit=60,  # 60 requests per minute
                window_seconds=60,
            ),
            LimitStrategy.TOKENS_PER_HOUR: RateLimit(
                strategy=LimitStrategy.TOKENS_PER_HOUR,
                limit=100_000,  # 100K tokens per hour
                window_seconds=3600,
            ),
            LimitStrategy.COST_PER_DAY: RateLimit(
                strategy=LimitStrategy.COST_PER_DAY,
                limit=1000,  # $10 equivalent per day
                window_seconds=86400,
            ),
            LimitStrategy.CONCURRENT_REQUESTS: RateLimit(
                strategy=LimitStrategy.CONCURRENT_REQUESTS,
                limit=10,  # Max 10 concurrent
                window_seconds=None,
            ),
        }

        # Model costs (relative units: GPT-4 = 2, GPT-3.5 = 0.5)
        self.model_costs = {
            "gpt-4": 2.0,
            "gpt-3.5-turbo": 0.5,
            "claude-opus": 2.0,
            "claude-sonnet": 1.0,
            "llama-70b": 0.3,
        }

    def check_limit(
        self,
        key: str,
        strategy: LimitStrategy,
        value: int = 1,
        limit: Optional[RateLimit] = None,
    ) -> RateLimitStatus:
        """
        Check if request is within rate limit.

        Args:
            key: Rate limit key (user_id, api_key, ip, etc.)
            strategy: Which limit strategy to check
            value: Amount to check (1 for request, tokens for token limit)
            limit: Optional override for default limit

        Returns:
            RateLimitStatus with current status and retry info
        """
        limit = limit or self.default_limits[strategy]
        now = datetime.now(timezone.utc)
        now_ts = now.timestamp()

        # Get or initialize key
        store_key = f"{key}:{strategy.value}"
        if store_key not in self._store:
            self._store[store_key] = []

        # Remove expired entries (outside window)
        window_start = now_ts - limit.window_seconds
        self._store[store_key] = [
            (ts, v) for ts, v in self._store[store_key]
            if ts > window_start
        ]

        # Calculate current usage
        current_value = sum(v for ts, v in self._store[store_key])
        remaining = limit.limit - current_value

        # Check if limit exceeded
        is_limited = current_value >= limit.limit
        warning_threshold = int(limit.limit * limit.soft_limit_threshold)
        threshold_exceeded = current_value >= warning_threshold

        # Calculate reset time
        if self._store[store_key]:
            oldest_ts = min(ts for ts, v in self._store[store_key])
            reset_at = datetime.fromtimestamp(
                oldest_ts + limit.window_seconds,
                tz=timezone.utc
            )
        else:
            reset_at = now + timedelta(seconds=limit.window_seconds)

        seconds_until_reset = max(0, int((reset_at - now).total_seconds()))

        return RateLimitStatus(
            strategy=strategy,
            limit=limit.limit,
            current=current_value,
            remaining=max(0, remaining),
            reset_at=reset_at,
            seconds_until_reset=seconds_until_reset,
            is_limited=is_limited,
            warning_threshold_exceeded=threshold_exceeded,
            retry_after_seconds=seconds_until_reset if is_limited else None,
        )

    def record(
        self,
        key: str,
        strategy: LimitStrategy,
        value: int = 1,
        limit: Optional[RateLimit] = None,
    ) -> RateLimitStatus:
        """
        Record a usage and return status.

        Args:
            key: Rate limit key
            strategy: Limit strategy
            value: Amount to record
            limit: Optional override

        Returns:
            Updated RateLimitStatus
        """
        # Check current status first
        status = self.check_limit(key, strategy, value, limit)

        if not status.is_limited:
            # Record the usage
            store_key = f"{key}:{strategy.value}"
            now_ts = datetime.now(timezone.utc).timestamp()
            self._store[store_key].append((now_ts, value))

            # Recheck status after recording
            status = self.check_limit(key, strategy, 0, limit)

        return status

    def record_concurrent(self, key: str, increment: int = 1) -> int:
        """
        Track concurrent requests.

        Args:
            key: Request identifier
            increment: 1 to start, -1 to end

        Returns:
            Current concurrent count
        """
        if key not in self._concurrent:
            self._concurrent[key] = 0

        self._concurrent[key] += increment
        return max(0, self._concurrent[key])

    def get_cost(self, model: str, tokens: int) -> float:
        """
        Calculate cost based on model and token count.

        Args:
            model: Model name
            tokens: Number of tokens

        Returns:
            Cost in relative units
        """
        cost_multiplier = self.model_costs.get(model, 1.0)
        # Simple calculation: ~1000 tokens = 1 unit cost
        base_cost = tokens / 1000.0
        return base_cost * cost_multiplier

    def check_all_limits(
        self,
        user_id: str,
        api_key: str,
        model: str,
        tokens: int,
    ) -> Dict[LimitStrategy, RateLimitStatus]:
        """
        Check all applicable limits for a request.

        Args:
            user_id: User identifier
            api_key: API key
            model: Model being used
            tokens: Token count

        Returns:
            Dict of strategy -> status for all limits
        """
        results = {}

        # Check request limit (per user)
        results[LimitStrategy.REQUESTS_PER_MINUTE] = self.check_limit(
            user_id, LimitStrategy.REQUESTS_PER_MINUTE, 1
        )

        # Check token limit (per API key)
        results[LimitStrategy.TOKENS_PER_HOUR] = self.check_limit(
            api_key, LimitStrategy.TOKENS_PER_HOUR, tokens
        )

        # Check cost limit (per user)
        cost = self.get_cost(model, tokens)
        results[LimitStrategy.COST_PER_DAY] = self.check_limit(
            user_id, LimitStrategy.COST_PER_DAY, int(cost * 1000)  # Scale to int
        )

        return results

    def record_all_limits(
        self,
        user_id: str,
        api_key: str,
        model: str,
        tokens: int,
    ) -> Dict[LimitStrategy, RateLimitStatus]:
        """
        Record usage across all limits.

        Args:
            user_id: User identifier
            api_key: API key
            model: Model being used
            tokens: Token count

        Returns:
            Dict of strategy -> status after recording
        """
        results = {}

        # Record request limit
        results[LimitStrategy.REQUESTS_PER_MINUTE] = self.record(
            user_id, LimitStrategy.REQUESTS_PER_MINUTE, 1
        )

        # Record token limit
        results[LimitStrategy.TOKENS_PER_HOUR] = self.record(
            api_key, LimitStrategy.TOKENS_PER_HOUR, tokens
        )

        # Record cost limit
        cost = self.get_cost(model, tokens)
        results[LimitStrategy.COST_PER_DAY] = self.record(
            user_id, LimitStrategy.COST_PER_DAY, int(cost * 1000)
        )

        return results

    def reset_user(self, user_id: str) -> None:
        """Reset all limits for a user (admin operation)."""
        for strategy in LimitStrategy:
            store_key = f"{user_id}:{strategy.value}"
            if store_key in self._store:
                del self._store[store_key]

        logger.info(f"Reset rate limits for user {user_id}")

    def get_stats(self) -> Dict:
        """Get rate limiter statistics."""
        return {
            "total_keys": len(self._store),
            "total_entries": sum(len(v) for v in self._store.values()),
            "concurrent_requests": sum(self._concurrent.values()),
        }
