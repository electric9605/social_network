import pytest
from httpx import AsyncClient
from app.main import app

@pytest.mark.asyncio
async def test_register():
    async with AsyncClient(app=app, base_url="http://test") as ac:
        response = await ac.post("/auth/register", json={
            "username": "testuser",
            "email": "test@example.com",
            "first_name": "Test",
            "last_name": "User",
            "password": "testpass123"
        })
    assert response.status_code in [200, 201, 400]
    if response.status_code == 201:
        assert "access_token" in response.json()

@pytest.mark.asyncio
async def test_register_duplicate():
    async with AsyncClient(app=app, base_url="http://test") as ac:
        await ac.post("/auth/register", json={
            "username": "testuser2",
            "email": "test2@example.com",
            "password": "testpass123"
        })
        response = await ac.post("/auth/register", json={
            "username": "testuser2",
            "email": "test2@example.com",
            "password": "testpass123"
        })
    assert response.status_code == 400

@pytest.mark.asyncio
async def test_login():
    async with AsyncClient(app=app, base_url="http://test") as ac:
        import time
        unique_id = int(time.time())
        
        register_response = await ac.post("/auth/register", json={
            "username": f"loginuser_{unique_id}",
            "email": f"login_{unique_id}@example.com",
            "password": "testpass123"
        })
        
        login_response = await ac.post("/auth/login", json={
            "username": f"loginuser_{unique_id}",
            "password": "testpass123"
        })
    assert login_response.status_code == 200
    assert "access_token" in login_response.json()