"""
API Routes for SentinelAI

Defines all API endpoints with proper documentation.
Uses Pydantic models for validation.
"""

import asyncio
import time
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Header, Query
from sqlalchemy.ext.asyncio import AsyncSession
import structlog

from config import settings
from database import get_db
from schemas import (
    HealthResponse,
    DetailedHealthResponse,
    UserCreate,
    UserResponse,
    APIKeyCreate,
    APIKeyResponse,
    APIKeyCreatedResponse,
    AIRequest,
    AIRequestResponse,
    DetectionResult,
    ConfigResponse,
)
from auth import (
    get_api_key_from_header,
    verify_api_key,
    APIKeyGenerator,
)
from errors import InvalidAPIKeyError, InjectionDetectedError
from injection_detector import InjectionDetectionService

logger = structlog.get_logger()

_injection_service = InjectionDetectionService()

# Create router
router = APIRouter(prefix="/api/v1", tags=["SentinelAI Gateway"])


# ============================================================================
# Health & Status Endpoints
# ============================================================================


@router.get("/health", tags=["Health"])
async def health_check() -> HealthResponse:
    """
    Simple health check endpoint.

    Returns status of the gateway.

    Returns:
        HealthResponse: Service health status
    """
    return HealthResponse(
        status="healthy",
        service="sentinel-ai-gateway",
        version="0.1.0",
        timestamp=datetime.now(timezone.utc),
    )


@router.get("/health/detailed", tags=["Health"])
async def health_detailed() -> DetailedHealthResponse:
    """
    Detailed health check with component status.

    Returns status of all components (API, Database, Cache, etc.).

    Returns:
        DetailedHealthResponse: Detailed health status
    """
    # TODO: Implement actual health checks
    # - Database: test connection
    # - Redis: test connection
    # - External services: check availability
    return DetailedHealthResponse(
        status="healthy",
        checks={
            "api": "ok",
            "database": "ok",
            "cache": "ok",
            "llm_service": "ok",
        },
        timestamp=datetime.now(timezone.utc),
    )


@router.get("/config", tags=["Configuration"])
async def get_config() -> ConfigResponse:
    """
    Get API configuration (non-sensitive).

    Returns information about enabled features and API version.

    Returns:
        ConfigResponse: Configuration details
    """
    from config import settings

    return ConfigResponse(
        api_version="0.1.0",
        environment=settings.environment,
        features={
            "injection_detection": settings.feature_injection_detection,
            "pii_detection": settings.feature_pii_detection,
            "governance": settings.feature_governance,
            "agent_monitoring": settings.feature_agent_monitoring,
            "output_filtering": settings.feature_output_filtering,
            "rag_security": settings.feature_rag_security,
        },
        timestamp=datetime.now(timezone.utc),
    )


# ============================================================================
# User Endpoints (Admin Only)
# ============================================================================


@router.post("/users", response_model=UserResponse, tags=["Users"])
async def create_user(
    user_data: UserCreate,
    authorization: str = Header(...),
) -> UserResponse:
    """
    Create a new user account.

    Requires admin authentication.

    Args:
        user_data: User creation details
        authorization: Authorization header

    Returns:
        UserResponse: Created user details

    Raises:
        UnauthorizedError: If not authorized
    """
    # TODO: Implement actual user creation
    # - Validate authorization header
    # - Check admin permissions
    # - Create user in database
    # - Return user details

    logger.info("user_created", email=user_data.email)

    return UserResponse(
        id="user-123",
        name=user_data.name,
        email=user_data.email,
        active=True,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )


# ============================================================================
# API Key Endpoints
# ============================================================================


@router.post("/api-keys", response_model=APIKeyCreatedResponse, tags=["API Keys"])
async def create_api_key(
    key_data: APIKeyCreate,
    authorization: str = Header(...),
    db: AsyncSession = Depends(get_db),
) -> APIKeyCreatedResponse:
    """
    Create a new API key for the authenticated user.

    The plain key is shown only once. Store it securely.

    Args:
        key_data: API key creation details
        authorization: Authorization header
        db: Database session (injected)

    Returns:
        APIKeyCreatedResponse: Created key with plain text (shown once!)

    Raises:
        UnauthorizedError: If not authenticated
    """
    api_key = await get_api_key_from_header(authorization)

    try:
        await verify_api_key(api_key, db)
    except InvalidAPIKeyError:
        logger.warning("invalid_api_key_provided")
        raise

    # TODO: Implement actual key creation
    # - Generate new key
    # - Hash for storage
    # - Store in database
    # - Return plain key (shown once)

    generated_key = APIKeyGenerator.generate()
    hashed_key = APIKeyGenerator.hash_key(generated_key)

    logger.info("api_key_created", key_prefix=APIKeyGenerator.get_prefix(generated_key))

    return APIKeyCreatedResponse(
        id="key-123",
        name=key_data.name,
        key=generated_key,
        key_prefix=APIKeyGenerator.get_prefix(generated_key),
        active=True,
        created_at=datetime.now(timezone.utc),
        expires_at=None,
    )


@router.get("/api-keys", response_model=list[APIKeyResponse], tags=["API Keys"])
async def list_api_keys(
    authorization: str = Header(...),
) -> list[APIKeyResponse]:
    """
    List API keys for the authenticated user.

    Does not return plain key values (already stored).

    Args:
        authorization: Authorization header

    Returns:
        list[APIKeyResponse]: User's API keys

    Raises:
        UnauthorizedError: If not authenticated
    """
    # TODO: Implement actual key listing
    # - Verify authorization
    # - Fetch user's keys from database
    # - Return (without plain values)

    return [
        APIKeyResponse(
            id="key-123",
            name="Production Key",
            key_prefix="sk_prod_abc12",
            active=True,
            created_at=datetime.now(timezone.utc),
            expires_at=None,
            last_used_at=datetime.now(timezone.utc),
        ),
    ]


# ============================================================================
# Main Request Processing Endpoint
# ============================================================================


@router.post("/requests", response_model=AIRequestResponse, tags=["Requests"])
async def process_ai_request(
    request: AIRequest,
    authorization: str = Header(...),
    x_request_id: str = Header(None),
    db: AsyncSession = Depends(get_db),
) -> AIRequestResponse:
    """
    Process an AI request through the security gateway.

    The gateway will:
    1. Authenticate the request
    2. Detect injection attacks (Phase 3)
    3. Log the request
    4. Return decision

    Args:
        request: AI request with prompt and parameters
        authorization: Authorization header with API key
        x_request_id: Optional request ID for tracing
        db: Database session (injected)

    Returns:
        AIRequestResponse: Decision (allowed/blocked) with metadata

    Raises:
        UnauthorizedError: If API key is invalid
        InjectionDetectedError: If injection attack detected
    """
    start = time.monotonic()

    api_key = await get_api_key_from_header(authorization)

    try:
        user_id = await verify_api_key(api_key, db)
    except InvalidAPIKeyError:
        logger.warning("request_rejected_invalid_key", x_request_id=x_request_id)
        raise

    # Phase 3: Injection detection
    risk_score = 0.0
    detection: DetectionResult | None = None

    if settings.feature_injection_detection:
        result = await asyncio.to_thread(
            _injection_service.detect,
            request.prompt,
            True,   # use_ml
            False,  # use_llm (requires Anthropic API key)
        )
        risk_score = result.risk_score

        if result.is_injection:
            logger.warning(
                "injection_detected",
                user_id=user_id,
                risk_score=risk_score,
                injection_type=str(result.injection_type),
                x_request_id=x_request_id,
            )
            raise InjectionDetectedError(
                detail=f"Injection attack detected (risk_score={risk_score:.2f})"
            )

        detection = DetectionResult(
            rule_score=result.risk_score if result.method == "rule-based" else None,
            ml_score=result.risk_score if "ml" in result.method else None,
            composite_score=risk_score,
            decision="ALLOW",
            reason=None,
            detection_methods=[result.method],
        )

    processing_time_ms = (time.monotonic() - start) * 1000

    logger.info(
        "request_processed",
        user_id=user_id,
        prompt_length=len(request.prompt),
        risk_score=risk_score,
        processing_time_ms=round(processing_time_ms, 2),
        x_request_id=x_request_id,
    )

    return AIRequestResponse(
        request_id=x_request_id or "req-123",
        status="allowed",
        tokens_used=len(request.prompt.split()),
        processing_time_ms=round(processing_time_ms, 2),
        risk_score=risk_score,
        detection=detection,
        timestamp=datetime.now(timezone.utc),
    )


# ============================================================================
# Metrics & Analytics
# ============================================================================


@router.get("/metrics", tags=["Metrics"])
async def get_metrics() -> dict:
    """
    Get system metrics for monitoring.

    Returns aggregate metrics about requests processed.

    Returns:
        dict: Metrics data
    """
    # TODO: Implement metrics collection
    # - Collect from database
    # - Return prometheus-compatible format

    return {
        "requests_total": 0,
        "requests_allowed": 0,
        "requests_blocked": 0,
        "avg_latency_ms": 0,
        "p99_latency_ms": 0,
    }


# ============================================================================
# Audit Logs
# ============================================================================


@router.get("/audit-logs", tags=["Audit"])
async def get_audit_logs(
    authorization: str = Header(...),
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
) -> dict:
    """
    Get audit logs (requires admin authentication).

    Args:
        authorization: Authorization header
        limit: Number of logs to return
        offset: Starting offset

    Returns:
        dict: Audit logs

    Raises:
        UnauthorizedError: If not authenticated
    """
    # TODO: Implement audit log retrieval
    # - Verify admin authentication
    # - Fetch logs from database
    # - Return paginated results

    return {
        "total": 0,
        "limit": limit,
        "offset": offset,
        "logs": [],
    }


# ============================================================================
# Utility Endpoints
# ============================================================================


@router.post("/test-injection", tags=["Testing"])
async def test_injection_detection(
    prompt: str = Query(...),
) -> dict:
    """
    Test injection detection on a prompt (development only).

    This endpoint is for testing the detection system.
    Not available in production.

    Args:
        prompt: Prompt to test

    Returns:
        dict: Detection results

    Raises:
        ConfigurationError: If not in development mode
    """
    from config import settings

    if settings.environment != "development":
        logger.warning("test_endpoint_called_in_production")
        raise ValueError("This endpoint is only available in development")

    logger.info("injection_test", prompt_length=len(prompt))

    # TODO: Implement detection test
    return {
        "prompt": prompt,
        "detection_available": settings.feature_injection_detection,
        "result": "test mode",
    }
