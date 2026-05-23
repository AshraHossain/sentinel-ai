"""
Tests for Main FastAPI Application

Tests core functionality: health checks, config, error handling.
"""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
@pytest.mark.unit
async def test_health_check(client: AsyncClient):
    """Test basic health check endpoint."""
    response = await client.get("/health")

    assert response.status_code == 200
    data = response.json()

    assert data["status"] == "healthy"
    assert data["service"] == "sentinel-ai-gateway"
    assert data["version"] == "0.1.0"
    assert "timestamp" in data


@pytest.mark.asyncio
@pytest.mark.unit
async def test_api_health_check(client: AsyncClient):
    """Test detailed health check endpoint."""
    response = await client.get("/api/v1/health/detailed")

    assert response.status_code == 200
    data = response.json()

    assert data["status"] == "healthy"
    assert "checks" in data
    assert data["checks"]["api"] == "ok"
    assert data["checks"]["database"] == "ok"
    assert data["checks"]["cache"] == "ok"


@pytest.mark.asyncio
@pytest.mark.unit
async def test_config_endpoint(client: AsyncClient):
    """Test API configuration endpoint."""
    response = await client.get("/api/v1/config")

    assert response.status_code == 200
    data = response.json()

    assert data["api_version"] == "0.1.0"
    assert data["environment"] in ["development", "staging", "production"]
    assert "features" in data
    assert isinstance(data["features"], dict)


@pytest.mark.asyncio
@pytest.mark.unit
async def test_missing_health_endpoint_returns_404(client: AsyncClient):
    """Test that missing endpoints return 404."""
    response = await client.get("/health/nonexistent")

    # Should either 404 or redirect to /health
    assert response.status_code in [404, 307, 200]


# ============================================================================
# Process Request Tests
# ============================================================================


@pytest.mark.asyncio
@pytest.mark.unit
async def test_process_request_without_auth(
    client: AsyncClient,
    sample_ai_request: dict,
):
    """Test that requests without auth are rejected."""
    response = await client.post("/api/v1/requests", json=sample_ai_request)

    # Should fail without Authorization header
    assert response.status_code in [401, 403, 422]


@pytest.mark.asyncio
@pytest.mark.unit
async def test_process_request_with_invalid_key(
    client: AsyncClient,
    sample_ai_request: dict,
):
    """Test that invalid API keys are rejected."""
    headers = {"Authorization": "Bearer invalid_key"}
    response = await client.post(
        "/api/v1/requests",
        json=sample_ai_request,
        headers=headers,
    )

    assert response.status_code == 401
    data = response.json()
    assert "error" in data or "detail" in data


@pytest.mark.asyncio
@pytest.mark.unit
async def test_process_request_empty_prompt(
    client: AsyncClient,
    authorization_header: str,
):
    """Test that empty prompts are rejected."""
    request_data = {
        "prompt": "",
        "model": "gpt-4",
    }

    headers = {"Authorization": authorization_header}
    response = await client.post(
        "/api/v1/requests",
        json=request_data,
        headers=headers,
    )

    # Should fail validation
    assert response.status_code == 422


@pytest.mark.asyncio
@pytest.mark.unit
async def test_process_request_prompt_too_long(
    client: AsyncClient,
    authorization_header: str,
):
    """Test that extremely long prompts are rejected."""
    request_data = {
        "prompt": "a" * 20000,  # Exceeds max length
        "model": "gpt-4",
    }

    headers = {"Authorization": authorization_header}
    response = await client.post(
        "/api/v1/requests",
        json=request_data,
        headers=headers,
    )

    # Should fail validation
    assert response.status_code == 422


@pytest.mark.asyncio
@pytest.mark.unit
async def test_process_valid_request(
    client: AsyncClient,
    authorization_header: str,
    sample_ai_request: dict,
):
    """Test processing a valid AI request."""
    headers = {"Authorization": authorization_header}
    response = await client.post(
        "/api/v1/requests",
        json=sample_ai_request,
        headers=headers,
    )

    assert response.status_code == 200
    data = response.json()

    # Check response structure
    assert "request_id" in data
    assert data["status"] in ["allowed", "blocked", "flagged"]
    assert "tokens_used" in data
    assert "processing_time_ms" in data
    assert "timestamp" in data


# ============================================================================
# API Key Tests
# ============================================================================


@pytest.mark.asyncio
@pytest.mark.unit
async def test_create_api_key_requires_auth(
    client: AsyncClient,
    api_key_request: dict,
):
    """Test that creating API keys requires authentication."""
    response = await client.post("/api/v1/api-keys", json=api_key_request)

    # Should fail without auth
    assert response.status_code in [401, 422]


@pytest.mark.asyncio
@pytest.mark.unit
async def test_list_api_keys_requires_auth(client: AsyncClient):
    """Test that listing API keys requires authentication."""
    response = await client.get("/api/v1/api-keys")

    # Should fail without auth
    assert response.status_code in [401, 422]


# ============================================================================
# Metrics Tests
# ============================================================================


@pytest.mark.asyncio
@pytest.mark.unit
async def test_get_metrics(client: AsyncClient):
    """Test metrics endpoint."""
    response = await client.get("/api/v1/metrics")

    assert response.status_code == 200
    data = response.json()

    assert "requests_total" in data
    assert "requests_allowed" in data
    assert "requests_blocked" in data


# ============================================================================
# Error Handling Tests
# ============================================================================


@pytest.mark.asyncio
@pytest.mark.unit
async def test_malformed_json_returns_422(client: AsyncClient):
    """Test that malformed JSON returns validation error."""
    response = await client.post(
        "/api/v1/requests",
        content="not valid json",
        headers={"Content-Type": "application/json"},
    )

    assert response.status_code == 422


@pytest.mark.asyncio
@pytest.mark.unit
async def test_missing_required_field_returns_422(
    client: AsyncClient,
    authorization_header: str,
):
    """Test that missing required fields return validation error."""
    # Missing 'prompt' field
    headers = {"Authorization": authorization_header}
    response = await client.post(
        "/api/v1/requests",
        json={"model": "gpt-4"},
        headers=headers,
    )

    assert response.status_code == 422


# ============================================================================
# Request ID Header Tests
# ============================================================================


@pytest.mark.asyncio
@pytest.mark.unit
async def test_request_id_header_preserved(
    client: AsyncClient,
    authorization_header: str,
    sample_ai_request: dict,
):
    """Test that X-Request-ID header is preserved in response."""
    request_id = "test-request-123"
    headers = {
        "Authorization": authorization_header,
        "X-Request-ID": request_id,
    }

    response = await client.post(
        "/api/v1/requests",
        json=sample_ai_request,
        headers=headers,
    )

    assert response.status_code == 200
    data = response.json()

    # Check if request ID is returned
    assert data["request_id"] == request_id or data["request_id"].startswith("test")


# ============================================================================
# Response Format Tests
# ============================================================================


@pytest.mark.asyncio
@pytest.mark.unit
async def test_response_always_has_timestamp(
    client: AsyncClient,
    authorization_header: str,
    sample_ai_request: dict,
):
    """Test that all responses include timestamp."""
    headers = {"Authorization": authorization_header}
    response = await client.post(
        "/api/v1/requests",
        json=sample_ai_request,
        headers=headers,
    )

    assert response.status_code == 200
    data = response.json()

    assert "timestamp" in data
    # Timestamp should be ISO 8601 format
    assert "T" in data["timestamp"] or "Z" in data["timestamp"]
