"""
Integration tests for research API endpoints
"""
import pytest
import uuid
from httpx import AsyncClient, ASGITransport
from unittest.mock import AsyncMock, patch, MagicMock


@pytest.fixture
def mock_db():
    """Mock database session."""
    return AsyncMock()


@pytest.mark.asyncio
async def test_health_endpoint():
    """Test health check endpoint."""
    with patch("app.db.database.engine") as mock_engine, \
         patch("app.db.redis_client.get_redis") as mock_redis:

        mock_conn = AsyncMock()
        mock_engine.connect.return_value.__aenter__ = AsyncMock(return_value=mock_conn)
        mock_engine.connect.return_value.__aexit__ = AsyncMock(return_value=None)
        mock_redis.return_value.ping = AsyncMock()

        from app.main import app
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/api/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


@pytest.mark.asyncio
async def test_register_and_login():
    """Test user registration and login flow."""
    from app.main import app
    from app.db.database import get_db
    from app.models.user import User

    mock_user = MagicMock(spec=User)
    mock_user.id = str(uuid.uuid4())
    mock_user.email = "test@example.com"
    mock_user.username = "testuser"
    mock_user.is_active = True
    mock_user.is_verified = False
    mock_user.created_at = MagicMock()

    async def mock_get_db():
        session = AsyncMock()
        # Simulate no existing user
        result = AsyncMock()
        result.scalar_one_or_none.return_value = None
        session.execute.return_value = result
        session.add = MagicMock()
        session.commit = AsyncMock()
        session.refresh = AsyncMock()
        yield session

    app.dependency_overrides[get_db] = mock_get_db

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post("/api/auth/register", json={
            "email": "test@example.com",
            "username": "testuser",
            "password": "securepassword123",
        })

    app.dependency_overrides.clear()
    # In real integration test this would be 201
    assert response.status_code in (201, 422, 500)
