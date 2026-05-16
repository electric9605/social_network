from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, desc
from sqlalchemy.orm import selectinload
import aiofiles
import os
from typing import Optional, List
from app.database import get_db
from app.models import User, Post, Like, Comment, followers
from app.schemas import UserResponse, PostResponse
from app.auth import get_current_user
from app.config import settings

router = APIRouter(prefix="/users", tags=["Users"])

@router.get("/me", response_model=UserResponse)
async def get_current_user_info(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    followers_count_result = await db.execute(
        select(func.count()).select_from(followers).where(followers.c.following_id == current_user.id)
    )
    followers_count = followers_count_result.scalar() or 0
    
    following_count_result = await db.execute(
        select(func.count()).select_from(followers).where(followers.c.follower_id == current_user.id)
    )
    following_count = following_count_result.scalar() or 0
    
    return UserResponse(
        id=current_user.id,
        username=current_user.username,
        email=current_user.email,
        first_name=current_user.first_name,
        last_name=current_user.last_name,
        avatar_url=current_user.avatar_url,
        created_at=current_user.created_at,
        followers_count=followers_count,
        following_count=following_count
    )

@router.post("/avatar")
async def upload_avatar(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    if not file.content_type.startswith("image/"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only image files allowed")
    
    os.makedirs(settings.upload_dir, exist_ok=True)
    
    file_extension = file.filename.split(".")[-1]
    file_name = f"avatar_{current_user.id}_{os.urandom(8).hex()}.{file_extension}"
    file_path = os.path.join(settings.upload_dir, file_name)
    
    async with aiofiles.open(file_path, "wb") as f:
        content = await file.read()
        await f.write(content)
    
    avatar_url = f"/uploads/{file_name}"
    current_user.avatar_url = avatar_url
    await db.commit()
    
    return {"avatar_url": avatar_url}

@router.post("/follow/{user_id}")
async def follow_user(
    user_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    if user_id == current_user.id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot follow yourself")
    
    result = await db.execute(select(User).where(User.id == user_id))
    user_to_follow = result.scalar_one_or_none()
    if not user_to_follow:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    
    check = await db.execute(
        select(followers).where(
            followers.c.follower_id == current_user.id,
            followers.c.following_id == user_id
        )
    )
    if check.scalar_one_or_none():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Already following")
    
    await db.execute(
        followers.insert().values(follower_id=current_user.id, following_id=user_id)
    )
    await db.commit()
    
    return {"message": "Now following user"}

@router.delete("/unfollow/{user_id}")
async def unfollow_user(
    user_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(followers).where(
            followers.c.follower_id == current_user.id,
            followers.c.following_id == user_id
        )
    )
    follow = result.scalar_one_or_none()
    
    if not follow:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not following")
    
    await db.execute(
        followers.delete().where(
            followers.c.follower_id == current_user.id,
            followers.c.following_id == user_id
        )
    )
    await db.commit()
    
    return {"message": "Unfollowed user"}

@router.get("/feed", response_model=List[PostResponse])
async def get_feed(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(followers.c.following_id).where(followers.c.follower_id == current_user.id)
    )
    following_ids = [row[0] for row in result.all()]
    following_ids.append(current_user.id)
    
    query = select(Post).options(selectinload(Post.author)).where(Post.user_id.in_(following_ids)).order_by(desc(Post.created_at)).offset(skip).limit(limit)
    posts_result = await db.execute(query)
    posts = posts_result.scalars().all()
    
    posts_response = []
    for post in posts:
        likes_count_result = await db.execute(select(func.count(Like.id)).where(Like.post_id == post.id))
        likes_count = likes_count_result.scalar() or 0
        
        comments_count_result = await db.execute(select(func.count(Comment.id)).where(Comment.post_id == post.id))
        comments_count = comments_count_result.scalar() or 0
        
        posts_response.append(PostResponse(
            id=post.id,
            title=post.title,
            content=post.content,
            created_at=post.created_at,
            updated_at=post.updated_at,
            user_id=post.user_id,
            author=UserResponse(
                id=post.author.id,
                username=post.author.username,
                email=post.author.email,
                first_name=post.author.first_name,
                last_name=post.author.last_name,
                avatar_url=post.author.avatar_url,
                created_at=post.author.created_at,
                followers_count=0,
                following_count=0
            ),
            sentiment=post.sentiment,
            age_rating=post.age_rating,
            likes_count=likes_count,
            comments_count=comments_count
        ))
    
    return posts_response