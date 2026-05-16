import pytest
from httpx import AsyncClient
from app.main import app

@pytest.mark.asyncio
async def test_create_post():
    async with AsyncClient(app=app, base_url="http://test") as ac:
        await ac.post("/auth/register", json={
            "username": "postuser",
            "email": "post@example.com",
            "password": "testpass123"
        })
        
        login_resp = await ac.post("/auth/login", json={
            "username": "postuser",
            "password": "testpass123"
        })
        token = login_resp.json()["access_token"]
        
        response = await ac.post("/posts/", 
            headers={"Authorization": f"Bearer {token}"},
            json={
                "title": "Test Post",
                "content": "Test content"
            }
        )
        assert response.status_code == 201
        assert response.json()["title"] == "Test Post"

@pytest.mark.asyncio
async def test_get_posts():
    async with AsyncClient(app=app, base_url="http://test") as ac:
        response = await ac.get("/posts/")
        assert response.status_code == 200
        assert isinstance(response.json(), list)

@pytest.mark.asyncio
async def test_get_single_post():
    async with AsyncClient(app=app, base_url="http://test") as ac:
        response = await ac.get("/posts/1")
        assert response.status_code in [200, 404]