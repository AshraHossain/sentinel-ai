"""
Authentication & Authorization Service

Handles API key validation, JWT tokens, and permission checks.
"""

import secrets
import string
from datetime import datetime, timezone, timedelta
from typing import Optional, Any
import structlog
from passlib.context import CryptContext
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from errors import InvalidAPIKeyError, UnauthorizedError

logger = structlog.get_logger()

# Password/hash context for bcrypt
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


class APIKeyGenerator:
    """Generate and validate API keys"""

    PREFIX = "sk_prod_"
    KEY_LENGTH = 32

    @staticmethod
    def generate() -> str:
        """
        Generate a new API key.

        Format: sk_prod_<32-char-random>
        Example: sk_prod_abc123xyz...

        Returns:
            str: Generated API key (shown only once)
        """
        # Generate random key
        random_part = "".join(
            secrets.choice(string.ascii_letters + string.digits) for _ in range(APIKeyGenerator.KEY_LENGTH)
        )
        return f"{APIKeyGenerator.PREFIX}{random_part}"

    @staticmethod
    def get_prefix(key: str) -> str:
        """
        Get the prefix of an API key (for lookups).

        Args:
            key: Full API key

        Returns:
            str: First 20 characters of the key (after prefix)
        """
        if not key.startswith(APIKeyGenerator.PREFIX):
            raise ValueError("Invalid API key format")
        return key[len(APIKeyGenerator.PREFIX) : len(APIKeyGenerator.PREFIX) + 20]

    @staticmethod
    def hash_key(key: str) -> str:
        """
        Hash an API key for storage.

        Never store plain keys. Hash using bcrypt.

        Args:
            key: Plain API key

        Returns:
            str: Hashed key (safe to store in database)
        """
        return pwd_context.hash(key)

    @staticmethod
    def verify_key(plain_key: str, hashed_key: str) -> bool:
        """
        Verify an API key against its hash.

        Args:
            plain_key: Plain API key from request
            hashed_key: Hashed key from database

        Returns:
            bool: True if key matches, False otherwise
        """
        return pwd_context.verify(plain_key, hashed_key)


class JWTManager:
    """JWT token management"""

    @staticmethod
    def create_token(
        user_id: str,
        secret_key: str,
        algorithm: str = "HS256",
        expires_in_hours: int = 24,
    ) -> str:
        """
        Create a JWT token for a user.

        Args:
            user_id: User ID to include in token
            secret_key: Secret key for signing
            algorithm: JWT algorithm (HS256, RS256, etc.)
            expires_in_hours: Token expiration in hours

        Returns:
            str: Encoded JWT token
        """
        import jwt

        now = datetime.now(timezone.utc)
        expires_at = now + timedelta(hours=expires_in_hours)

        payload = {
            "user_id": user_id,
            "iat": now,
            "exp": expires_at,
        }

        token = jwt.encode(payload, secret_key, algorithm=algorithm)
        logger.info("token_created", user_id=user_id, expires_at=expires_at.isoformat())

        return token

    @staticmethod
    def verify_token(
        token: str,
        secret_key: str,
        algorithm: str = "HS256",
    ) -> dict[str, Any]:
        """
        Verify and decode a JWT token.

        Args:
            token: JWT token to verify
            secret_key: Secret key for signing
            algorithm: JWT algorithm

        Returns:
            dict: Token payload

        Raises:
            UnauthorizedError: If token is invalid or expired
        """
        import jwt

        try:
            payload = jwt.decode(token, secret_key, algorithms=[algorithm])
            return payload
        except jwt.ExpiredSignatureError:
            logger.warning("token_expired")
            raise UnauthorizedError("Token has expired")
        except jwt.InvalidTokenError as e:
            logger.warning("token_invalid", error=str(e))
            raise UnauthorizedError("Invalid token")


class PermissionManager:
    """Permission and role management"""

    # Role definitions
    ROLES = {
        "admin": ["*"],  # Full access
        "analyst": ["read:requests", "read:logs", "read:metrics"],
        "operator": ["read:requests", "write:requests"],
        "viewer": ["read:metrics"],
    }

    @staticmethod
    def has_permission(user_role: str, required_permission: str) -> bool:
        """
        Check if user has required permission.

        Args:
            user_role: User's role
            required_permission: Required permission string

        Returns:
            bool: True if user has permission
        """
        if user_role not in PermissionManager.ROLES:
            logger.warning("unknown_role", role=user_role)
            return False

        permissions = PermissionManager.ROLES[user_role]

        # Admin has all permissions
        if "*" in permissions:
            return True

        # Exact match
        if required_permission in permissions:
            return True

        # Wildcard match (e.g., "read:*" matches "read:requests")
        for perm in permissions:
            if perm.endswith("*"):
                prefix = perm[:-1]
                if required_permission.startswith(prefix):
                    return True

        return False


class SessionManager:
    """Session management"""

    @staticmethod
    def create_session_token(user_id: str) -> str:
        """
        Create a session token.

        Args:
            user_id: User ID

        Returns:
            str: Session token
        """
        token = secrets.token_urlsafe(32)
        logger.info("session_created", user_id=user_id, token_prefix=token[:20])
        return token

    @staticmethod
    def validate_session_token(token: str) -> bool:
        """
        Validate a session token (placeholder).

        In production, check against database.

        Args:
            token: Session token

        Returns:
            bool: True if valid
        """
        # TODO: Implement session validation against database
        return token is not None and len(token) > 0


# ============================================================================
# Dependency Functions for FastAPI
# ============================================================================


async def get_api_key_from_header(authorization: Optional[str] = None) -> str:
    """
    Extract API key from Authorization header.

    Expected format: "Bearer <api_key>" or "<api_key>"

    Args:
        authorization: Authorization header value

    Returns:
        str: API key

    Raises:
        InvalidAPIKeyError: If header is missing or malformed
    """
    if not authorization:
        logger.warning("missing_authorization_header")
        raise InvalidAPIKeyError(detail="Authorization header is required")

    parts = authorization.split()

    if len(parts) == 1:
        # Assume it's the key itself
        return parts[0]
    elif len(parts) == 2 and parts[0].lower() == "bearer":
        return parts[1]
    else:
        logger.warning("invalid_authorization_format")
        raise InvalidAPIKeyError(detail="Invalid authorization header format")


async def verify_api_key(api_key: str, db: Optional[AsyncSession] = None) -> str:
    """
    Verify API key against the database and return user ID.

    Steps:
    1. Extract key prefix from incoming key
    2. Look up APIKey record by prefix
    3. Verify bcrypt hash matches
    4. Check key is active and not expired
    5. Update last_used_at

    Args:
        api_key: Plain API key from request header
        db: Async DB session (falls back to dev placeholder when None)

    Returns:
        str: User ID associated with the key

    Raises:
        InvalidAPIKeyError: If key is invalid, expired, or not found
    """
    if not api_key or len(api_key) < 10:
        logger.warning("invalid_api_key_format")
        raise InvalidAPIKeyError(detail="Invalid API key format")

    if db is None:
        logger.info("api_key_verified_no_db", key_prefix=api_key[:20])
        return "user_default_dev"

    # Import here to avoid circular imports at module load
    from database import APIKey as APIKeyModel

    try:
        key_prefix = APIKeyGenerator.get_prefix(api_key)
    except ValueError:
        logger.warning("invalid_api_key_prefix")
        raise InvalidAPIKeyError(detail="Invalid API key format")

    result = await db.execute(
        select(APIKeyModel).where(
            APIKeyModel.key_prefix == key_prefix,
            APIKeyModel.active.is_(True),
        )
    )
    db_key = result.scalar_one_or_none()

    if db_key is None:
        logger.warning("api_key_not_found", key_prefix=key_prefix)
        raise InvalidAPIKeyError(detail="Invalid API key")

    if db_key.expires_at and db_key.expires_at < datetime.now(timezone.utc):
        logger.warning("api_key_expired", key_prefix=key_prefix)
        raise InvalidAPIKeyError(detail="API key has expired")

    if not APIKeyGenerator.verify_key(api_key, db_key.key_hash):
        logger.warning("api_key_hash_mismatch", key_prefix=key_prefix)
        raise InvalidAPIKeyError(detail="Invalid API key")

    db_key.last_used_at = datetime.now(timezone.utc)
    await db.commit()

    logger.info("api_key_verified", key_prefix=key_prefix, user_id=db_key.user_id)
    return db_key.user_id
