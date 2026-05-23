"""
Phase 2 Routes - Enhanced with Gateway Features

New/Updated endpoints:
- Rate limiting enforcement
- Token counting
- Metrics dashboard endpoints
- Session management
- Cost tracking
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import JSONResponse
from datetime import datetime, timezone
import time
from typing import Optional

from rate_limiter import RateLimiter, LimitStrategy
from token_counter import TokenCounter
from metrics_service import MetricsService, RequestMetric

router = APIRouter()

# Service instances (would be injected in production)
rate_limiter = RateLimiter()
token_counter = TokenCounter()
metrics_service = MetricsService()


# ============================================================================
# Rate Limiting Endpoints
# ============================================================================


@router.get("/api/v1/rate-limits/{user_id}")
async def get_rate_limits(
    user_id: str,
    auth_user_id: str = Depends(lambda: "user-123"),  # From auth
) -> dict:
    """
    Get current rate limit status for user.

    Includes:
    - Requests per minute
    - Tokens per hour
    - Cost per day
    - Retry-after if limited
    """
    # Check all limits
    req_limit = rate_limiter.check_limit(
        user_id, LimitStrategy.REQUESTS_PER_MINUTE
    )
    token_limit = rate_limiter.check_limit(
        user_id, LimitStrategy.TOKENS_PER_HOUR
    )
    cost_limit = rate_limiter.check_limit(
        user_id, LimitStrategy.COST_PER_DAY
    )

    return {
        "user_id": user_id,
        "limits": {
            "requests_per_minute": {
                "limit": req_limit.limit,
                "current": req_limit.current,
                "remaining": req_limit.remaining,
                "reset_at": req_limit.reset_at.isoformat(),
                "is_limited": req_limit.is_limited,
            },
            "tokens_per_hour": {
                "limit": token_limit.limit,
                "current": token_limit.current,
                "remaining": token_limit.remaining,
                "reset_at": token_limit.reset_at.isoformat(),
                "is_limited": token_limit.is_limited,
            },
            "cost_per_day": {
                "limit": cost_limit.limit,
                "current": cost_limit.current,
                "remaining": cost_limit.remaining,
                "reset_at": cost_limit.reset_at.isoformat(),
                "is_limited": cost_limit.is_limited,
            },
        },
        "any_limit_exceeded": any([
            req_limit.is_limited,
            token_limit.is_limited,
            cost_limit.is_limited,
        ]),
    }


@router.post("/api/v1/rate-limits/reset")
async def reset_rate_limit(
    user_id: str,
    auth_role: str = Depends(lambda: "admin"),  # From auth
) -> dict:
    """
    Reset rate limits for user (admin only).
    """
    if auth_role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")

    rate_limiter.reset_user(user_id)
    return {
        "status": "success",
        "message": f"Rate limits reset for user {user_id}",
    }


# ============================================================================
# Token Counting Endpoints
# ============================================================================


@router.post("/api/v1/tokens/estimate")
async def estimate_tokens(
    prompt: str,
    model: str = "gpt-4",
    max_tokens: int = 1000,
    system_prompt: Optional[str] = None,
) -> dict:
    """
    Estimate token count for a prompt before making request.

    This helps users understand costs before API calls.
    """
    estimate = token_counter.estimate_total(
        prompt=prompt,
        model=model,
        max_tokens=max_tokens,
        system_prompt=system_prompt,
    )

    cost = token_counter.estimate_cost(estimate.total_estimated_tokens, model)

    return {
        "prompt_tokens": estimate.prompt_tokens,
        "estimated_response_tokens": estimate.estimated_response_tokens,
        "total_estimated_tokens": estimate.total_estimated_tokens,
        "confidence": f"{estimate.confidence * 100:.0f}%",
        "estimated_cost": {
            "usd": round(cost, 6),
            "model": model,
        },
    }


@router.get("/api/v1/tokens/stats")
async def get_token_stats() -> dict:
    """Get token counter statistics."""
    stats = token_counter.get_stats()
    return {
        "total_prompts_estimated": stats["total_prompts_counted"],
        "total_tokens_estimated": stats["total_tokens_estimated"],
        "models_supported": list(stats["models_used"]),
        "avg_tokens_per_prompt": stats["avg_tokens_per_prompt"],
        "supported_models": token_counter.get_model_support(),
    }


# ============================================================================
# Metrics & Observability Endpoints
# ============================================================================


@router.get("/api/v1/metrics/dashboard")
async def get_metrics_dashboard(
    period: str = Query("1h", regex="^(1m|5m|1h|24h)$"),
) -> dict:
    """
    Get metrics dashboard with aggregated statistics.

    Periods:
    - 1m: Last 1 minute
    - 5m: Last 5 minutes
    - 1h: Last hour
    - 24h: Last 24 hours
    """
    period_map = {
        "1m": 60,
        "5m": 300,
        "1h": 3600,
        "24h": 86400,
    }
    seconds = period_map[period]

    metrics = metrics_service.get_window_metrics(seconds)

    return {
        "period": period,
        "timestamp": metrics.timestamp.isoformat(),
        "requests": {
            "total": metrics.total_requests,
            "allowed": metrics.requests_allowed,
            "blocked": metrics.requests_blocked,
            "flagged": metrics.requests_flagged,
            "errors": metrics.requests_errored,
            "success_rate": f"{metrics.success_rate}%",
        },
        "latency": {
            "avg_ms": metrics.avg_latency_ms,
            "p50_ms": metrics.p50_latency_ms,
            "p95_ms": metrics.p95_latency_ms,
            "p99_ms": metrics.p99_latency_ms,
            "min_ms": metrics.min_latency_ms,
            "max_ms": metrics.max_latency_ms,
        },
        "tokens": {
            "total": metrics.total_tokens,
            "avg_per_request": metrics.avg_tokens_per_request,
        },
        "cost": {
            "total_usd": metrics.total_cost,
        },
        "models": metrics.models,
        "top_errors": metrics.top_errors,
        "rate_limit_events": metrics.rate_limit_events,
    }


@router.get("/api/v1/metrics/user/{user_id}")
async def get_user_metrics(
    user_id: str,
    period: str = Query("24h", regex="^(1h|24h|7d)$"),
) -> dict:
    """
    Get metrics for specific user.
    """
    period_map = {
        "1h": 3600,
        "24h": 86400,
        "7d": 604800,
    }
    seconds = period_map[period]

    metrics = metrics_service.get_metrics_by_user(user_id, seconds)
    return metrics


@router.get("/api/v1/metrics/models/{model}")
async def get_model_metrics(
    model: str,
) -> dict:
    """
    Get metrics for specific model.
    """
    metrics = metrics_service.get_metrics_by_model(model)
    return metrics


@router.get("/api/v1/metrics/health")
async def get_metrics_health() -> dict:
    """Get metrics service health status."""
    return metrics_service.get_health_check()


# ============================================================================
# Session Management (New in Phase 2)
# ============================================================================


@router.post("/api/v1/sessions")
async def create_session(
    user_id: str,
    ip_address: str,
    user_agent: str,
) -> dict:
    """
    Create a new session for tracking user activity.

    Sessions are used to group related requests and track
    user behavior patterns.
    """
    from datetime import datetime, timezone
    import uuid

    session_id = str(uuid.uuid4())
    started_at = datetime.now(timezone.utc)

    return {
        "session_id": session_id,
        "user_id": user_id,
        "started_at": started_at.isoformat(),
        "ip_address": ip_address,
        "user_agent": user_agent,
    }


@router.get("/api/v1/sessions/{session_id}")
async def get_session(session_id: str) -> dict:
    """
    Get session details and activity.
    """
    # In production, fetch from database
    return {
        "session_id": session_id,
        "status": "active",
        "requests": 0,
        "tokens_used": 0,
        "duration_minutes": 0,
    }


@router.post("/api/v1/sessions/{session_id}/end")
async def end_session(session_id: str) -> dict:
    """
    End a session and summarize activity.
    """
    return {
        "session_id": session_id,
        "status": "ended",
        "ended_at": datetime.now(timezone.utc).isoformat(),
        "total_requests": 0,
        "total_tokens": 0,
        "total_cost": 0.0,
    }


# ============================================================================
# Gateway Status Endpoints
# ============================================================================


@router.get("/api/v1/gateway/status")
async def get_gateway_status() -> dict:
    """
    Get gateway status including rate limiter and metrics health.
    """
    limiter_stats = rate_limiter.get_stats()
    metrics_health = metrics_service.get_health_check()

    return {
        "status": "operational",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "rate_limiter": {
            "total_keys": limiter_stats["total_keys"],
            "total_entries": limiter_stats["total_entries"],
            "concurrent_requests": limiter_stats["concurrent_requests"],
        },
        "metrics": metrics_health,
    }


@router.get("/api/v1/gateway/performance")
async def get_gateway_performance() -> dict:
    """
    Get gateway performance metrics.
    """
    metrics = metrics_service.get_window_metrics(300)  # Last 5 minutes

    return {
        "period_seconds": 300,
        "requests_processed": metrics.total_requests,
        "avg_latency_ms": metrics.avg_latency_ms,
        "p99_latency_ms": metrics.p99_latency_ms,
        "success_rate": f"{metrics.success_rate}%",
        "requests_per_second": round(
            metrics.total_requests / 300, 2
        ),
        "tokens_per_second": round(
            metrics.total_tokens / 300, 0
        ),
    }
