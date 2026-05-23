"""
Custom Exception Classes for SentinelAI

All exceptions inherit from SentinelAIError for consistent handling.
Includes HTTP status codes and error details for API responses.
"""

from typing import Optional, Any


class SentinelAIError(Exception):
    """Base exception for all SentinelAI errors"""

    def __init__(
        self,
        error_code: str,
        message: str,
        detail: Optional[str] = None,
        status_code: int = 500,
        **kwargs: Any,
    ) -> None:
        """
        Initialize SentinelAI error.

        Args:
            error_code: Machine-readable error code
            message: Human-readable error message
            detail: Additional details
            status_code: HTTP status code
            **kwargs: Additional error context
        """
        self.error_code = error_code
        self.message = message
        self.detail = detail
        self.status_code = status_code
        self.context = kwargs
        super().__init__(self.message)


# ============================================================================
# Authentication & Authorization
# ============================================================================


class UnauthorizedError(SentinelAIError):
    """Raised when authentication fails"""

    def __init__(self, message: str = "Unauthorized", detail: Optional[str] = None, **kwargs: Any) -> None:
        super().__init__(
            error_code="unauthorized",
            message=message,
            detail=detail,
            status_code=401,
            **kwargs,
        )


class InvalidAPIKeyError(UnauthorizedError):
    """Raised when API key is invalid or expired"""

    def __init__(self, detail: Optional[str] = None, **kwargs: Any) -> None:
        super().__init__(
            message="Invalid or expired API key",
            detail=detail or "Please check your API key and try again",
            **kwargs,
        )


class ForbiddenError(SentinelAIError):
    """Raised when user lacks permissions"""

    def __init__(self, message: str = "Forbidden", detail: Optional[str] = None, **kwargs: Any) -> None:
        super().__init__(
            error_code="forbidden",
            message=message,
            detail=detail,
            status_code=403,
            **kwargs,
        )


# ============================================================================
# Rate Limiting
# ============================================================================


class RateLimitError(SentinelAIError):
    """Raised when rate limit is exceeded"""

    def __init__(
        self,
        message: str = "Rate limit exceeded",
        retry_after: Optional[int] = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(
            error_code="rate_limit_exceeded",
            message=message,
            status_code=429,
            **kwargs,
        )
        self.retry_after = retry_after


# ============================================================================
# Request Validation
# ============================================================================


class ValidationError(SentinelAIError):
    """Raised when request validation fails"""

    def __init__(
        self,
        message: str = "Validation failed",
        detail: Optional[str] = None,
        field_errors: Optional[dict[str, str]] = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(
            error_code="validation_error",
            message=message,
            detail=detail,
            status_code=422,
            **kwargs,
        )
        self.field_errors = field_errors or {}


class InvalidPromptError(ValidationError):
    """Raised when prompt is invalid"""

    def __init__(self, detail: Optional[str] = None, **kwargs: Any) -> None:
        super().__init__(
            message="Invalid prompt",
            detail=detail or "Prompt must be non-empty and less than 10000 characters",
            **kwargs,
        )


# ============================================================================
# Security & Detection
# ============================================================================


class InjectionDetectedError(SentinelAIError):
    """Raised when prompt injection is detected"""

    def __init__(
        self,
        message: str = "Prompt injection detected",
        risk_score: Optional[float] = None,
        detection_method: Optional[str] = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(
            error_code="injection_detected",
            message=message,
            status_code=400,
            **kwargs,
        )
        self.risk_score = risk_score
        self.detection_method = detection_method


class SecurityPolicyViolation(SentinelAIError):
    """Raised when request violates security policy"""

    def __init__(
        self,
        message: str = "Security policy violation",
        policy: Optional[str] = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(
            error_code="policy_violation",
            message=message,
            status_code=400,
            **kwargs,
        )
        self.policy = policy


class BlockedContentError(SentinelAIError):
    """Raised when content is blocked (output filtering)"""

    def __init__(
        self,
        message: str = "Content blocked",
        reason: Optional[str] = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(
            error_code="content_blocked",
            message=message,
            detail=reason,
            status_code=400,
            **kwargs,
        )


# ============================================================================
# Database & Data
# ============================================================================


class DatabaseError(SentinelAIError):
    """Raised when database operation fails"""

    def __init__(
        self,
        message: str = "Database error",
        detail: Optional[str] = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(
            error_code="database_error",
            message=message,
            detail=detail,
            status_code=500,
            **kwargs,
        )


class NotFoundError(SentinelAIError):
    """Raised when resource not found"""

    def __init__(
        self,
        message: str = "Resource not found",
        resource: Optional[str] = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(
            error_code="not_found",
            message=message,
            detail=f"{resource} not found" if resource else None,
            status_code=404,
            **kwargs,
        )


class ConflictError(SentinelAIError):
    """Raised when resource already exists or conflicts"""

    def __init__(
        self,
        message: str = "Resource conflict",
        detail: Optional[str] = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(
            error_code="conflict",
            message=message,
            detail=detail,
            status_code=409,
            **kwargs,
        )


# ============================================================================
# External Services
# ============================================================================


class ExternalServiceError(SentinelAIError):
    """Raised when external service call fails"""

    def __init__(
        self,
        message: str = "External service error",
        service: Optional[str] = None,
        status_code: int = 502,
        **kwargs: Any,
    ) -> None:
        super().__init__(
            error_code="external_service_error",
            message=message,
            detail=f"{service} service unavailable" if service else None,
            status_code=status_code,
            **kwargs,
        )


class TimeoutError(ExternalServiceError):  # noqa: F821
    """Raised when operation times out"""

    def __init__(self, message: str = "Operation timeout", **kwargs: Any) -> None:
        super().__init__(
            error_code="timeout",
            message=message,
            service=None,
            status_code=504,
            **kwargs,
        )


# ============================================================================
# Internal Errors
# ============================================================================


class InternalError(SentinelAIError):
    """Raised when internal error occurs"""

    def __init__(
        self,
        message: str = "Internal server error",
        detail: Optional[str] = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(
            error_code="internal_error",
            message=message,
            detail=detail,
            status_code=500,
            **kwargs,
        )


class ConfigurationError(SentinelAIError):
    """Raised when configuration is invalid"""

    def __init__(
        self,
        message: str = "Configuration error",
        detail: Optional[str] = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(
            error_code="configuration_error",
            message=message,
            detail=detail,
            status_code=500,
            **kwargs,
        )
