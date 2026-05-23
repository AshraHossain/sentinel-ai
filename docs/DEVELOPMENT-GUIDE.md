# SentinelAI Development Guide

## Quick Start (5 minutes)

### Prerequisites
- Docker & Docker Compose installed
- Python 3.11+ (for local development)
- Git
- ~2 GB disk space for containers

### Get Running

```bash
# 1. Clone the repository
git clone https://github.com/sentinel-ai/sentinel-ai.git
cd sentinel-ai

# 2. Copy environment file
cp .env.example .env

# 3. Start all services
docker-compose up

# 4. In another terminal, run migrations
docker-compose exec api alembic upgrade head

# 5. Check health
curl http://localhost:8000/health

# 6. View API docs
# Open http://localhost:8000/api/docs in your browser
```

**That's it!** You now have a working SentinelAI gateway running locally.

---

## Development Environment Setup

### Option A: Docker (Recommended)

```bash
# Start services
docker-compose up

# Stop services
docker-compose down

# View logs
docker-compose logs -f api

# Run a command in the container
docker-compose exec api bash
docker-compose exec api pytest
```

### Option B: Local Python (Advanced)

```bash
# Install Poetry
pip install poetry==1.7.0

# Install dependencies
poetry install

# Create .env file
cp .env.example .env
# Update DATABASE_URL and REDIS_URL to point to local services

# Start PostgreSQL (separate terminal)
# (Ensure PostgreSQL 15+ is installed and running)

# Start Redis (separate terminal)
# (Ensure Redis 7+ is installed and running)

# Run the app
poetry run uvicorn src.main:app --reload

# Run tests
poetry run pytest
```

---

## Project Structure

```
sentinel-ai/
├── src/                        # Source code
│   ├── main.py                # FastAPI app factory
│   ├── config.py              # Configuration & settings
│   ├── errors.py              # Custom exceptions
│   │
│   ├── models/
│   │   ├── __init__.py
│   │   ├── database.py        # SQLAlchemy ORM models
│   │   └── schemas.py         # Pydantic request/response schemas
│   │
│   ├── api/
│   │   ├── __init__.py
│   │   ├── routes.py          # API endpoints
│   │   └── middleware.py      # Middleware components
│   │
│   ├── services/              # Business logic
│   │   ├── __init__.py
│   │   ├── auth.py            # Authentication & authorization
│   │   ├── database.py        # Database operations
│   │   ├── detection.py       # Injection detection (Phase 3+)
│   │   └── pii.py             # PII detection (Phase 4+)
│   │
│   └── utils/                 # Utilities
│       ├── __init__.py
│       ├── logging.py         # Logging configuration
│       └── validators.py      # Input validation helpers
│
├── tests/
│   ├── conftest.py            # pytest configuration & fixtures
│   ├── unit/                  # Unit tests
│   │   ├── test_main.py
│   │   ├── test_auth.py
│   │   └── test_detection.py
│   ├── integration/           # Integration tests
│   │   ├── test_api.py
│   │   └── test_database.py
│   └── fixtures/              # Test data
│       └── requests.json
│
├── alembic/                   # Database migrations
│   ├── env.py
│   ├── script.py.mako
│   └── versions/              # Migration files
│
├── docker/                    # Docker configurations
│   ├── Dockerfile            # Production image
│   └── docker-compose.yml    # Development stack
│
├── .github/
│   └── workflows/
│       └── ci-cd.yml         # GitHub Actions pipeline
│
├── docs/                      # Documentation
│   ├── architecture.md       # System design
│   ├── api.md                # API documentation
│   └── deployment.md         # Deployment guide
│
├── .cursorrules              # AI coding rules
├── .env.example              # Environment template
├── .gitignore                # Git ignore rules
├── .pre-commit-config.yaml   # Pre-commit hooks
├── pyproject.toml            # Poetry & tool config
├── README.md                 # Project overview
├── DEVELOPMENT-GUIDE.md      # This file
├── Dockerfile                # Production image
└── docker-compose.yml        # Development stack
```

---

## Common Development Tasks

### 1. Running Tests

```bash
# Run all tests
pytest

# Run with coverage report
pytest --cov=src --cov-report=html

# Run specific test file
pytest tests/unit/test_main.py

# Run tests matching a pattern
pytest -k "test_health"

# Run tests in verbose mode
pytest -v

# Run with detailed output and print statements
pytest -vv -s
```

### 2. Code Formatting & Linting

```bash
# Format code with Black
black src tests

# Sort imports with isort
isort src tests

# Check code style (without modifying)
black --check src tests
isort --check-only src tests

# Lint with flake8
flake8 src tests

# Type checking with mypy
mypy src --strict

# Security scanning
bandit -r src

# All checks at once
poetry run pytest  # Runs pre-commit internally
```

### 3. Pre-commit Hooks

```bash
# Install pre-commit hooks
pre-commit install

# Run hooks manually
pre-commit run --all-files

# Bypass hooks (not recommended)
git commit --no-verify
```

### 4. Database Migrations

```bash
# Create a new migration
alembic revision --autogenerate -m "Add users table"

# Apply migrations (one)
alembic upgrade +1

# Apply all migrations
alembic upgrade head

# Rollback one migration
alembic downgrade -1

# View migration history
alembic history

# Current database state
alembic current
```

### 5. Adding a New API Endpoint

**Step 1: Create Pydantic schemas** in `src/models/schemas.py`

```python
from pydantic import BaseModel, Field

class MyRequestSchema(BaseModel):
    prompt: str = Field(..., min_length=1, max_length=10000)
    user_id: str

class MyResponseSchema(BaseModel):
    status: str
    message: str
```

**Step 2: Add route** in `src/api/routes.py`

```python
from fastapi import APIRouter, Depends
from src.models.schemas import MyRequestSchema, MyResponseSchema
from src.services.auth import verify_api_key

router = APIRouter()

@router.post("/api/v1/my-endpoint")
async def my_endpoint(
    request: MyRequestSchema,
    user_id: str = Depends(verify_api_key)
) -> MyResponseSchema:
    """
    My new endpoint description.

    Args:
        request: The request payload
        user_id: Authenticated user ID

    Returns:
        MyResponseSchema: The response payload

    Raises:
        HTTPException: If something goes wrong
    """
    logger.info("my_endpoint_called", user_id=user_id)
    
    # TODO: Implement business logic
    
    return MyResponseSchema(status="success", message="Done")
```

**Step 3: Register route** in `src/main.py`

```python
from src.api.routes import router as api_router

app.include_router(api_router)
```

**Step 4: Write tests** in `tests/unit/test_api.py`

```python
@pytest.mark.asyncio
async def test_my_endpoint_success(client):
    """Test successful endpoint call."""
    response = await client.post(
        "/api/v1/my-endpoint",
        json={"prompt": "test", "user_id": "user123"}
    )
    
    assert response.status_code == 200
    assert response.json()["status"] == "success"

@pytest.mark.asyncio
async def test_my_endpoint_invalid_input(client):
    """Test endpoint with invalid input."""
    response = await client.post(
        "/api/v1/my-endpoint",
        json={"prompt": ""}  # Empty prompt
    )
    
    assert response.status_code == 422  # Validation error
```

### 6. Adding Database Support

**Step 1: Create SQLAlchemy model** in `src/models/database.py`

```python
from sqlalchemy import String, Integer, DateTime
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime

class MyEntity(Base):
    __tablename__ = "my_entities"
    
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        index=True
    )
```

**Step 2: Create migration**

```bash
alembic revision --autogenerate -m "Add my_entities table"
```

**Step 3: Review migration** in `alembic/versions/`

```python
def upgrade() -> None:
    op.create_table(
        'my_entities',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )

def downgrade() -> None:
    op.drop_table('my_entities')
```

**Step 4: Apply migration**

```bash
alembic upgrade head
```

**Step 5: Use in code** in `src/services/`

```python
async def create_entity(name: str, db: AsyncSession) -> MyEntity:
    entity = MyEntity(name=name)
    db.add(entity)
    await db.commit()
    await db.refresh(entity)
    return entity
```

### 7. Debugging

**Using print statements in tests:**

```bash
pytest -vv -s  # -s shows print output
```

**Using pdb debugger:**

```python
import pdb; pdb.set_trace()  # Stops execution here

# Then in the pdb prompt:
# n - next line
# s - step into function
# c - continue
# p variable_name - print variable
# l - list source code
# h - help
```

**Using log levels:**

```bash
# Set LOG_LEVEL in .env to "debug"
LOG_LEVEL=debug
```

**Viewing database directly:**

```bash
# Access PostgreSQL
docker-compose exec db psql -U sentinel -d sentinel

# Useful commands:
# \dt - list tables
# \d table_name - describe table
# SELECT * FROM table_name; - query table
# \q - quit
```

**Viewing application logs:**

```bash
docker-compose logs -f api     # Follow logs
docker-compose logs api        # Show all logs
docker-compose logs --tail 50  # Last 50 lines
```

---

## Writing Tests

### Unit Tests

```python
# File: tests/unit/test_my_module.py

import pytest
from unittest.mock import MagicMock, patch

@pytest.fixture
def my_service():
    """Fixture providing MyService instance."""
    return MyService()

def test_my_function_returns_expected_value(my_service):
    """Test that function returns expected value."""
    result = my_service.my_function(42)
    assert result == 84

def test_my_function_with_invalid_input(my_service):
    """Test that function handles invalid input."""
    with pytest.raises(ValueError):
        my_service.my_function(-1)

@patch('src.services.external_api.call')
def test_my_function_calls_external_api(mock_call, my_service):
    """Test that function calls external API."""
    mock_call.return_value = {"result": "success"}
    
    result = my_service.my_function()
    
    assert mock_call.called
    assert result == "success"
```

### Integration Tests

```python
# File: tests/integration/test_api.py

import pytest
from httpx import AsyncClient

@pytest.mark.asyncio
async def test_api_endpoint_end_to_end(client, db):
    """Test complete endpoint flow."""
    # Create test data
    await db.execute(insert(User).values(id="test1", name="Test"))
    
    # Call endpoint
    response = await client.get("/api/v1/users/test1")
    
    # Verify response
    assert response.status_code == 200
    assert response.json()["name"] == "Test"
```

### Test Fixtures

```python
# File: tests/conftest.py

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession

@pytest.fixture
async def db():
    """Database session for testing."""
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    
    async with async_session() as session:
        yield session

@pytest.fixture
async def client(db):
    """HTTP test client."""
    app = create_app()
    app.dependency_overrides[get_db] = lambda: db
    
    async with AsyncClient(app=app, base_url="http://test") as client:
        yield client
```

---

## Docker Commands Reference

```bash
# View running containers
docker-compose ps

# View specific service logs
docker-compose logs api
docker-compose logs db
docker-compose logs cache

# Execute command in container
docker-compose exec api bash
docker-compose exec api python -m pytest

# Rebuild image
docker-compose build api

# Remove containers and volumes
docker-compose down -v

# Pull latest images
docker-compose pull

# Restart services
docker-compose restart api
docker-compose restart db

# View resource usage
docker stats

# Inspect container
docker inspect <container_id>
```

---

## Environment Variables

Create a `.env` file based on `.env.example`:

```bash
cp .env.example .env
```

**Key variables:**

| Variable | Purpose | Example |
|----------|---------|---------|
| `ENVIRONMENT` | Dev/staging/prod | `development` |
| `LOG_LEVEL` | Logging verbosity | `info`, `debug` |
| `DATABASE_URL` | PostgreSQL connection | `postgresql://user:pass@localhost/db` |
| `REDIS_URL` | Redis connection | `redis://localhost:6379` |
| `SECRET_KEY` | JWT signing key | `change-me-in-production` |
| `CORS_ORIGINS` | Allowed origins | `http://localhost:3000` |

---

## Troubleshooting

### Port Already in Use

```bash
# Find what's using port 8000
lsof -i :8000

# Kill the process
kill -9 <PID>

# Or change port in docker-compose.yml
```

### Database Connection Issues

```bash
# Check if database is running
docker-compose ps

# View database logs
docker-compose logs db

# Connect directly to verify
docker-compose exec db psql -U sentinel -d sentinel -c "SELECT 1"
```

### Tests Failing

```bash
# Ensure database is clean
docker-compose exec api alembic downgrade base
docker-compose exec api alembic upgrade head

# Re-run tests
docker-compose exec api pytest

# Check test logs
docker-compose logs api
```

### Import Errors

```bash
# Ensure dependencies are installed
poetry install

# Verify PYTHONPATH
export PYTHONPATH="${PYTHONPATH}:$(pwd)"

# Reinstall in container
docker-compose exec api pip install -e .
```

---

## Git Workflow

```bash
# Create a new branch
git checkout -b feature/my-feature

# Make changes, commit
git add .
git commit -m "feat: add my feature"

# Push to GitHub
git push origin feature/my-feature

# Create Pull Request on GitHub
# Request review from teammates

# Once approved and CI passes, squash and merge
```

### Commit Message Format

```
<type>(<scope>): <subject>

<body>

Fixes #<issue_number>
```

**Types:**
- `feat` - New feature
- `fix` - Bug fix
- `docs` - Documentation
- `style` - Code style (formatting)
- `refactor` - Code refactoring
- `test` - Adding/updating tests
- `chore` - Maintenance tasks
- `ci` - CI/CD changes

**Example:**

```
feat(api): add prompt injection detection

Add rule-based detection for common jailbreak attempts.
Implements scoring that combines multiple detection methods.

Fixes #123
```

---

## Performance Tips

- **Use async properly** - Don't block the event loop
- **Index database queries** - Add indexes on frequently queried columns
- **Cache responses** - Use Redis for frequently accessed data
- **Profile before optimizing** - Use Python profilers to find bottlenecks
- **Monitor in production** - Use metrics and tracing to identify issues

---

## Resources

- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [SQLAlchemy 2.0](https://docs.sqlalchemy.org/20/)
- [Pydantic V2](https://docs.pydantic.dev/latest/)
- [Pytest Documentation](https://docs.pytest.org/)
- [Alembic Documentation](https://alembic.sqlalchemy.org/)
- [Docker Documentation](https://docs.docker.com/)
- [Poetry Documentation](https://python-poetry.org/)

---

## Getting Help

1. Check the documentation in `docs/` folder
2. Review existing code in `src/` for examples
3. Search GitHub issues for similar problems
4. Ask in team Slack or Discord
5. Check CI/CD logs for error details

---

**Last Updated:** May 22, 2026
**Status:** Phase 1 Foundation
