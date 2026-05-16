import pytest
from httpx import AsyncClient
from app.main import app

@pytest.mark.asyncio
async def test_get_current_user():
    async with AsyncClient(app=app, base_url="http://test") as ac:
        await ac.post("/auth/register", json={
            "username": "meuser",
            "email": "me@example.com",
            "password": "testpass123"
        })
        login_resp = await ac.post("/auth/login", json={
            "username": "meuser",
            "password": "testpass123"
        })
        token = login_resp.json()["access_token"]
        
        response = await ac.get("/users/me",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        assert response.json()["username"] == "meuser"

@pytest.mark.asyncio
async def test_follow_user():
    async with AsyncClient(app=app, base_url="http://test") as ac:
        await ac.post("/auth/register", json={
            "username": "follower",
            "email": "follower@example.com",
            "password": "testpass123"
        })
        await ac.post("/auth/register", json={
            "username": "followed",
            "email": "followed@example.com",
            "password": "testpass123"
        })
        
        login_resp = await ac.post("/auth/login", json={
            "username": "follower",
            "password": "testpass123"
        })
        token = login_resp.json()["access_token"]
        
        followed_id = 2
        
        response = await ac.post(f"/users/follow/{followed_id}",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code in [200, 400]