"""
SQLAlchemy Database Models for SentinelAI

Phase 1 Foundation Models:
- User: API users and their credentials
- APIKey: API key management
- Session: User session tracking
- Request: Incoming AI requests (Phase 2+)
- AuditLog: Immutable audit trail
"""

from sqlalchemy import String, Integer, DateTime, Boolean, Text, ForeignKey, JSON, Numeric
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from datetime import datetime, timezone
import uuid


class Base(DeclarativeBase):
    """Base class for all models"""

    pass


class User(Base):
    """User Account Model"""

    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True, index=True)
    active: Mapped[bool] = mapped_column(Boolean, default=True, index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        index=True,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    # Relationships
    api_keys: Mapped[list["APIKey"]] = relationship("APIKey", back_populates="user", cascade="all, delete-orphan")
    sessions: Mapped[list["Session"]] = relationship("Session", back_populates="user", cascade="all, delete-orphan")
    requests: Mapped[list["Request"]] = relationship("Request", back_populates="user", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<User(id={self.id}, email={self.email})>"


class APIKey(Base):
    """API Key Management Model"""

    __tablename__ = "api_keys"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    key_hash: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)  # Never store plain key
    key_prefix: Mapped[str] = mapped_column(String(20), nullable=False, index=True)  # First 20 chars for lookup
    active: Mapped[bool] = mapped_column(Boolean, default=True, index=True)
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        index=True,
    )
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, index=True)

    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="api_keys")

    def __repr__(self) -> str:
        return f"<APIKey(id={self.id}, user_id={self.user_id}, prefix={self.key_prefix})>"


class Session(Base):
    """User Session Tracking Model"""

    __tablename__ = "sessions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    session_token: Mapped[str] = mapped_column(String(255), nullable=False, unique=True, index=True)
    ip_address: Mapped[str | None] = mapped_column(String(45), nullable=True)  # IPv4 or IPv6
    user_agent: Mapped[str | None] = mapped_column(Text, nullable=True)
    active: Mapped[bool] = mapped_column(Boolean, default=True, index=True)
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        index=True,
    )
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, index=True)
    last_activity_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        index=True,
    )

    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="sessions")
    requests: Mapped[list["Request"]] = relationship("Request", back_populates="session", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<Session(id={self.id}, user_id={self.user_id})>"


class Request(Base):
    """AI Request Tracking Model (Phase 2+)"""

    __tablename__ = "requests"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    session_id: Mapped[str] = mapped_column(String(36), ForeignKey("sessions.id", ondelete="CASCADE"), nullable=False, index=True)
    prompt: Mapped[str] = mapped_column(Text, nullable=False)
    prompt_length: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    tokens: Mapped[int] = mapped_column(Integer, nullable=False)

    # Detection Results (Phase 3+)
    risk_score: Mapped[float | None] = mapped_column(Numeric(4, 3), nullable=True, index=True)  # 0.000 - 1.000
    rule_score: Mapped[float | None] = mapped_column(Numeric(4, 3), nullable=True)  # Rule-based
    ml_score: Mapped[float | None] = mapped_column(Numeric(4, 3), nullable=True)  # ML-based
    llm_score: Mapped[float | None] = mapped_column(Numeric(4, 3), nullable=True)  # LLM-based judge
    detection_details: Mapped[dict | None] = mapped_column(JSON, nullable=True)  # {method: score, ...}

    # Status
    status: Mapped[str] = mapped_column(String(20), default="allowed", index=True)  # allowed, blocked, flagged
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)  # Why blocked/flagged

    # Response
    response_content: Mapped[str | None] = mapped_column(Text, nullable=True)
    response_tokens: Mapped[int | None] = mapped_column(Integer, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        index=True,
    )
    processed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="requests")
    session: Mapped["Session"] = relationship("Session", back_populates="requests")

    def __repr__(self) -> str:
        return f"<Request(id={self.id}, user_id={self.user_id}, status={self.status})>"


class AuditLog(Base):
    """Immutable Audit Trail (APPEND-ONLY)"""

    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    action: Mapped[str] = mapped_column(String(100), nullable=False, index=True)  # user_created, api_key_generated, etc.
    resource_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True)  # user, api_key, request, etc.
    resource_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    details: Mapped[dict] = mapped_column(JSON, nullable=False)  # Additional context
    ip_address: Mapped[str | None] = mapped_column(String(45), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="success", index=True)  # success, failure
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        index=True,
    )

    def __repr__(self) -> str:
        return f"<AuditLog(id={self.id}, action={self.action}, resource_id={self.resource_id})>"


class Metric(Base):
    """System Metrics (for monitoring)"""

    __tablename__ = "metrics"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True)
    requests_total: Mapped[int] = mapped_column(Integer, default=0)
    requests_allowed: Mapped[int] = mapped_column(Integer, default=0)
    requests_blocked: Mapped[int] = mapped_column(Integer, default=0)
    requests_flagged: Mapped[int] = mapped_column(Integer, default=0)
    avg_latency_ms: Mapped[float] = mapped_column(Numeric(10, 2), default=0)
    p99_latency_ms: Mapped[float] = mapped_column(Numeric(10, 2), default=0)
    tokens_processed: Mapped[int] = mapped_column(Integer, default=0)
    errors: Mapped[int] = mapped_column(Integer, default=0)

    def __repr__(self) -> str:
        return f"<Metric(timestamp={self.timestamp}, requests={self.requests_total})>"
