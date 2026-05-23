"""
SentinelAI Gateway - Main Application Entry Point

Phase 1 Foundation: Core FastAPI application with middleware setup
"""

import structlog
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from datetime import datetime
import time

# Configure structured logging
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
        structlog.processors.JSONRenderer()
    ],
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger()


# ============================================================================
# Lifespan Events
# ============================================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application startup and shutdown"""
    # Startup
    logger.info("sentinel_ai_startup", version="0.1.0", timestamp=datetime.utcnow().isoformat())
    yield
    # Shutdown
    logger.info("sentinel_ai_shutdown", timestamp=datetime.utcnow().isoformat())


# ============================================================================
# Application Factory
# ============================================================================

def create_app() -> FastAPI:
    """Create and configure the FastAPI application"""

    app = FastAPI(
        title="SentinelAI Gateway",
        description="Enterprise AI Security & Governance Platform",
        version="0.1.0",
        openapi_url="/api/openapi.json",
        docs_url="/api/docs",
        redoc_url="/api/redoc",
        lifespan=lifespan,
    )

    # ========================================================================
    # Middleware
    # ========================================================================

    # CORS Middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],  # Configure per environment
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Request/Response logging middleware
    @app.middleware("http")
    async def log_requests(request: Request, call_next):
        request_id = request.headers.get("x-request-id", "unknown")
        start_time = time.time()

        # Log request
        logger.info(
            "request_received",
            request_id=request_id,
            method=request.method,
            path=request.url.path,
            client=request.client.host if request.client else "unknown",
            timestamp=datetime.utcnow().isoformat(),
        )

        try:
            response = await call_next(request)
            duration = time.time() - start_time

            # Log response
            logger.info(
                "request_completed",
                request_id=request_id,
                status_code=response.status_code,
                duration_ms=round(duration * 1000, 2),
                timestamp=datetime.utcnow().isoformat(),
            )

            response.headers["x-request-id"] = request_id
            response.headers["x-response-time"] = str(duration)
            return response

        except Exception as e:
            duration = time.time() - start_time
            logger.error(
                "request_failed",
                request_id=request_id,
                error=str(e),
                duration_ms=round(duration * 1000, 2),
                timestamp=datetime.utcnow().isoformat(),
            )
            raise

    # ========================================================================
    # Routes
    # ========================================================================

    @app.get("/health")
    async def health_check() -> dict:
        """Health check endpoint"""
        return {
            "status": "healthy",
            "service": "sentinel-ai-gateway",
            "version": "0.1.0",
            "timestamp": datetime.utcnow().isoformat(),
        }

    @app.get("/api/v1/health")
    async def api_health() -> dict:
        """API health check with detailed status"""
        return {
            "status": "healthy",
            "checks": {
                "api": "ok",
                "database": "ok",  # TODO: implement actual check
                "cache": "ok",     # TODO: implement actual check
            },
            "timestamp": datetime.utcnow().isoformat(),
        }

    @app.get("/api/metrics")
    async def metrics() -> dict:
        """Prometheus metrics endpoint (placeholder)"""
        # TODO: Integrate prometheus_client and expose metrics
        return {
            "requests_total": 0,
            "request_latency_ms": 0,
        }

    @app.post("/api/v1/requests")
    async def process_request(request: Request) -> dict:
        """
        Main gateway endpoint for AI requests

        TODO: Implement detection pipeline
        - Request validation
        - Authentication
        - Rate limiting
        - Token counting
        - Injection detection (Phase 3)
        - Logging
        """
        return {
            "status": "success",
            "message": "Phase 1 foundation working",
            "phase": "Phase 1 - Foundation",
        }

    # ========================================================================
    # Exception Handlers
    # ========================================================================

    @app.exception_handler(Exception)
    async def general_exception_handler(request: Request, exc: Exception):
        """Handle unexpected exceptions"""
        logger.error(
            "unhandled_exception",
            error=str(exc),
            path=request.url.path,
            method=request.method,
        )
        return JSONResponse(
            status_code=500,
            content={
                "error": "internal_server_error",
                "message": "An unexpected error occurred",
            },
        )

    return app


# ============================================================================
# Application Instance
# ============================================================================

app = create_app()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info",
    )
