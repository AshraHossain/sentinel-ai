"""
Configuration Management for SentinelAI

Handles environment variables, secrets, and application settings.
Uses Pydantic for validation and type safety.
"""

from pydantic_settings import BaseSettings
from typing import Optional
import logging


class Settings(BaseSettings):
    """Application Settings from Environment Variables"""

    # ========================================================================
    # Environment
    # ========================================================================
    environment: str = "development"
    debug: bool = False
    log_level: str = "info"

    # ========================================================================
    # Server
    # ========================================================================
    api_title: str = "SentinelAI Gateway"
    api_version: str = "0.1.0"
    api_description: str = "Enterprise AI Security & Governance Platform"
    api_host: str = "0.0.0.0"
    api_port: int = 8000

    # ========================================================================
    # Database
    # ========================================================================
    database_url: str = "postgresql://sentinel:sentinel_dev@db:5432/sentinel"
    database_pool_size: int = 20
    database_max_overflow: int = 10
    database_pool_pre_ping: bool = True
    database_echo: bool = False

    # ========================================================================
    # Redis
    # ========================================================================
    redis_url: str = "redis://cache:6379/0"
    redis_db: int = 0
    redis_ttl_seconds: int = 3600

    # ========================================================================
    # Security
    # ========================================================================
    secret_key: str = "change-me-in-production"
    jwt_algorithm: str = "HS256"
    jwt_expiration_hours: int = 24
    api_key_hash_algorithm: str = "bcrypt"

    # ========================================================================
    # CORS
    # ========================================================================
    cors_origins: list[str] = ["http://localhost:3000", "http://localhost:8000"]
    cors_credentials: bool = True
    cors_methods: list[str] = ["*"]
    cors_headers: list[str] = ["*"]

    # ========================================================================
    # Observability
    # ========================================================================
    jaeger_enabled: bool = False
    jaeger_host: str = "localhost"
    jaeger_port: int = 6831
    prometheus_enabled: bool = False

    # ========================================================================
    # ML Models
    # ========================================================================
    embeddings_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    embeddings_cache_dir: str = "/app/.cache/models"

    # ========================================================================
    # Feature Flags (Phase-based)
    # ========================================================================
    feature_injection_detection: bool = False  # Phase 3
    feature_pii_detection: bool = False  # Phase 4
    feature_governance: bool = False  # Phase 5
    feature_agent_monitoring: bool = False  # Phase 6
    feature_output_filtering: bool = False  # Phase 7
    feature_rag_security: bool = False  # Phase 8

    class Config:
        """Pydantic config"""

        env_file = ".env"
        case_sensitive = False


def get_settings() -> Settings:
    """Get settings instance (cached)"""
    return Settings()


settings = get_settings()


def configure_logging() -> None:
    """Configure structured logging based on settings"""
    import structlog

    log_level_map = {
        "debug": logging.DEBUG,
        "info": logging.INFO,
        "warning": logging.WARNING,
        "error": logging.ERROR,
        "critical": logging.CRITICAL,
    }

    log_level = log_level_map.get(settings.log_level.lower(), logging.INFO)

    # Configure structlog
    structlog.configure(
        processors=[
            structlog.stdlib.filter_by_level,
            structlog.stdlib.add_logger_name,
            structlog.stdlib.add_log_level,
            structlog.stdlib.PositionalArgumentsFormatter(),
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.UnicodeDecoder(),
            structlog.processors.JSONRenderer(),
        ],
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )

    # Configure standard logging
    logging.basicConfig(
        format="%(message)s",
        level=log_level,
    )


# Configure logging on import
configure_logging()
