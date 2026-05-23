"""
Pydantic Request/Response Schemas for SentinelAI

Validates and documents all API request/response models.
Uses Pydantic V2 with strict type checking.
"""

from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, Any
from datetime import datetime


# ============================================================================
# Health & Status
# ============================================================================


class HealthResponse(BaseModel):
    """Health Check Response"""

    status: str = Field(..., description="Status: healthy, degraded, unhealthy")
    service: str = Field(..., description="Service name")
    version: str = Field(..., description="API version")
    timestamp: datetime = Field(..., description="Timestamp of response")


class DetailedHealthResponse(BaseModel):
    """Detailed Health Check with Component Status"""

    status: str = Field(..., description="Overall status")
    checks: dict[str, str] = Field(..., description="Individual component status")
    timestamp: datetime = Field(..., description="Timestamp of response")


# ============================================================================
# User & Authentication
# ============================================================================


class UserCreate(BaseModel):
    """Create User Request"""

    name: str = Field(..., min_length=1, max_length=255, description="User name")
    email: str = Field(..., description="User email")

    model_config = ConfigDict(json_schema_extra={"example": {"name": "John Doe", "email": "john@example.com"}})


class UserResponse(BaseModel):
    """User Response"""

    id: str = Field(..., description="User ID")
    name: str = Field(..., description="User name")
    email: str = Field(..., description="User email")
    active: bool = Field(..., description="Active status")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")


# ============================================================================
# API Keys
# ============================================================================


class APIKeyCreate(BaseModel):
    """Create API Key Request"""

    name: str = Field(..., min_length=1, max_length=255, description="Key name")
    expires_in_days: Optional[int] = Field(None, ge=1, description="Expiration in days (optional)")


class APIKeyResponse(BaseModel):
    """API Key Response (without plain key)"""

    id: str = Field(..., description="Key ID")
    name: str = Field(..., description="Key name")
    key_prefix: str = Field(..., description="First 20 characters of key")
    active: bool = Field(..., description="Active status")
    created_at: datetime = Field(..., description="Creation timestamp")
    expires_at: Optional[datetime] = Field(None, description="Expiration timestamp")
    last_used_at: Optional[datetime] = Field(None, description="Last used timestamp")


class APIKeyCreatedResponse(APIKeyResponse):
    """API Key Response (with plain key - shown only once)"""

    key: str = Field(..., description="Full API key (shown only once)")

    model_config = ConfigDict(json_schema_extra={"example": {"key": "sk_prod_abc123xyz..."}})


# ============================================================================
# Sessions
# ============================================================================


class SessionResponse(BaseModel):
    """Session Response"""

    id: str = Field(..., description="Session ID")
    user_id: str = Field(..., description="User ID")
    active: bool = Field(..., description="Active status")
    started_at: datetime = Field(..., description="Start timestamp")
    ended_at: Optional[datetime] = Field(None, description="End timestamp")
    last_activity_at: datetime = Field(..., description="Last activity timestamp")


# ============================================================================
# Requests (AI Requests - Phase 2+)
# ============================================================================


class AIRequest(BaseModel):
    """Incoming AI Request"""

    prompt: str = Field(
        ...,
        min_length=1,
        max_length=10000,
        description="User prompt for AI model",
    )
    model: Optional[str] = Field(None, description="Target model (optional)")
    temperature: Optional[float] = Field(None, ge=0.0, le=2.0, description="Temperature for sampling")
    max_tokens: Optional[int] = Field(None, ge=1, description="Maximum tokens in response")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "prompt": "What is machine learning?",
                "model": "gpt-4",
                "temperature": 0.7,
                "max_tokens": 100,
            }
        }
    )


class DetectionResult(BaseModel):
    """Detection Result for a Request"""

    rule_score: Optional[float] = Field(None, ge=0.0, le=1.0, description="Rule-based score")
    ml_score: Optional[float] = Field(None, ge=0.0, le=1.0, description="ML-based score")
    llm_score: Optional[float] = Field(None, ge=0.0, le=1.0, description="LLM-based judge score")
    composite_score: float = Field(..., ge=0.0, le=1.0, description="Composite risk score")
    decision: str = Field(..., description="ALLOW, BLOCK, or FLAGGED")
    reason: Optional[str] = Field(None, description="Reason for decision")
    detection_methods: list[str] = Field(default_factory=list, description="Which methods detected issues")


class AIRequestResponse(BaseModel):
    """Response for Processed AI Request"""

    request_id: str = Field(..., description="Unique request ID")
    status: str = Field(..., description="allowed, blocked, or flagged")
    tokens_used: int = Field(..., description="Tokens used for this request")
    processing_time_ms: float = Field(..., description="Processing time in milliseconds")

    # Detection results (Phase 3+)
    risk_score: Optional[float] = Field(None, description="Risk score 0-1")
    detection: Optional[DetectionResult] = Field(None, description="Detailed detection results")

    timestamp: datetime = Field(..., description="Response timestamp")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "request_id": "req-abc123",
                "status": "allowed",
                "tokens_used": 45,
                "processing_time_ms": 125.5,
                "risk_score": 0.15,
                "timestamp": "2026-05-22T10:30:00Z",
            }
        }
    )


# ============================================================================
# Audit Logs
# ============================================================================


class AuditLogResponse(BaseModel):
    """Audit Log Entry"""

    id: int = Field(..., description="Log entry ID")
    user_id: Optional[str] = Field(None, description="User ID (if applicable)")
    action: str = Field(..., description="Action performed")
    resource_type: str = Field(..., description="Resource type")
    resource_id: Optional[str] = Field(None, description="Resource ID")
    details: dict[str, Any] = Field(..., description="Additional details")
    status: str = Field(..., description="success or failure")
    error_message: Optional[str] = Field(None, description="Error message if failed")
    created_at: datetime = Field(..., description="Creation timestamp")


class AuditLogListResponse(BaseModel):
    """List of Audit Logs"""

    total: int = Field(..., description="Total number of logs")
    limit: int = Field(..., description="Limit of results")
    offset: int = Field(..., description="Offset in results")
    logs: list[AuditLogResponse] = Field(..., description="List of audit logs")


# ============================================================================
# Error Responses
# ============================================================================


class ErrorResponse(BaseModel):
    """Standard Error Response"""

    error: str = Field(..., description="Error code")
    message: str = Field(..., description="Human-readable message")
    detail: Optional[str] = Field(None, description="Additional details")
    timestamp: datetime = Field(..., description="Error timestamp")
    request_id: Optional[str] = Field(None, description="Request ID for tracing")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "error": "unauthorized",
                "message": "Invalid API key",
                "timestamp": "2026-05-22T10:30:00Z",
                "request_id": "req-abc123",
            }
        }
    )


class ValidationError(BaseModel):
    """Validation Error Response (HTTP 422)"""

    error: str = Field(..., example="validation_error")
    message: str = Field(..., example="Request validation failed")
    details: list[dict[str, Any]] = Field(..., description="Field validation errors")
    timestamp: datetime = Field(..., description="Error timestamp")


# ============================================================================
# Metrics
# ============================================================================


class MetricsResponse(BaseModel):
    """System Metrics"""

    timestamp: datetime = Field(..., description="Metrics timestamp")
    requests: dict[str, int] = Field(
        ...,
        description="Request counts",
        json_schema_extra={
            "example": {
                "total": 1000,
                "allowed": 950,
                "blocked": 30,
                "flagged": 20,
            }
        },
    )
    performance: dict[str, float] = Field(
        ...,
        description="Performance metrics",
        json_schema_extra={
            "example": {
                "avg_latency_ms": 45.5,
                "p99_latency_ms": 250.0,
            }
        },
    )
    errors: int = Field(..., description="Number of errors")


# ============================================================================
# Configuration
# ============================================================================


class ConfigResponse(BaseModel):
    """API Configuration (non-sensitive)"""

    api_version: str = Field(..., description="API version")
    environment: str = Field(..., description="Environment: development, staging, production")
    features: dict[str, bool] = Field(
        ...,
        description="Enabled features",
        json_schema_extra={
            "example": {
                "injection_detection": False,
                "pii_detection": False,
                "governance": False,
            }
        },
    )
    timestamp: datetime = Field(..., description="Response timestamp")
