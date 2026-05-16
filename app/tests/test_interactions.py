import pytest
from httpx import AsyncClient
from app.main import app

@pytest.mark.asyncio
async def test_like_post():
    async with AsyncClient(app=app, base_url="http://test") as ac:
        await ac.post("/auth/register", json={
            "username": "likeuser",
            "email": "like@example.com",
            "password": "testpass123"
        })
        login_resp = await ac.post("/auth/login", json={
            "username": "likeuser",
            "password": "testpass123"
        })
        token = login_resp.json()["access_token"]
        
        post_resp = await ac.post("/posts/",
            headers={"Authorization": f"Bearer {token}"},
            json={"title": "Post to like", "content": "Content"}
        )
        post_id = post_resp.json()["id"]
        
        response = await ac.post(f"/interactions/like/{post_id}",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200

@pytest.mark.asyncio
async def test_comment_on_post():
    async with AsyncClient(app=app, base_url="http://test") as ac:
        await ac.post("/auth/register", json={
            "username": "commentuser",
            "email": "comment@example.com",
            "password": "testpass123"
        })
        login_resp = await ac.post("/auth/login", json={
            "username": "commentuser",
            "password": "testpass123"
        })
        token = login_resp.json()["access_token"]
        
        post_resp = await ac.post("/posts/",
            headers={"Authorization": f"Bearer {token}"},
            json={"title": "Post to comment", "content": "Content"}
        )
        post_id = post_resp.json()["id"]
        
        response = await ac.post(f"/interactions/comment/{post_id}",
            headers={"Authorization": f"Bearer {token}"},
            json={"content": "Great post!"}
        )
        assert response.status_code == 201
        assert "content" in response.json()