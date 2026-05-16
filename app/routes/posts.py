from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, desc
from sqlalchemy.orm import selectinload
from typing import Optional, List
from app.database import get_db
from app.models import User, Post, Like, Comment
from app.schemas import PostCreate, PostUpdate, PostResponse, UserResponse
from app.auth import get_current_user
from app.ai_service import AIService

router = APIRouter(prefix="/posts", tags=["Posts"])

@router.post("/", response_model=PostResponse, status_code=status.HTTP_201_CREATED)
async def create_post(
    post_data: PostCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    ai_analysis = AIService.analyze_post(post_data.content, post_data.title)
    
    new_post = Post(
        title=post_data.title,
        content=post_data.content,
        user_id=current_user.id,
        sentiment=ai_analysis["sentiment"],
        age_rating=ai_analysis["age_rating"]
    )
    
    db.add(new_post)
    await db.commit()
    await db.refresh(new_post)
    
    result = await db.execute(select(User).where(User.id == current_user.id))
    author = result.scalar_one()
    
    return PostResponse(
        id=new_post.id,
        title=new_post.title,
        content=new_post.content,
        created_at=new_post.created_at,
        updated_at=new_post.updated_at,
        user_id=new_post.user_id,
        author=UserResponse(
            id=author.id,
            username=author.username,
            email=author.email,
            first_name=author.first_name,
            last_name=author.last_name,
            avatar_url=author.avatar_url,
            created_at=author.created_at,
            followers_count=0,
            following_count=0
        ),
        sentiment=new_post.sentiment,
        age_rating=new_post.age_rating,
        likes_count=0,
        comments_count=0
    )

@router.get("/", response_model=List[PostResponse])
async def get_posts(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    user_id: Optional[int] = None,
    sentiment: Optional[str] = None,
    age_rating: Optional[int] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    db: AsyncSession = Depends(get_db)
):
    query = select(Post).options(selectinload(Post.author))
    
    if user_id:
        query = query.where(Post.user_id == user_id)
    if sentiment:
        query = query.where(Post.sentiment == sentiment)
    if age_rating:
        query = query.where(Post.age_rating == age_rating)
    if date_from:
        query = query.where(Post.created_at >= date_from)
    if date_to:
        query = query.where(Post.created_at <= date_to)
    
    query = query.order_by(desc(Post.created_at)).offset(skip).limit(limit)
    result = await db.execute(query)
    posts = result.scalars().all()
    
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

@router.get("/{post_id}", response_model=PostResponse)
async def get_post(post_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Post).options(selectinload(Post.author)).where(Post.id == post_id)
    )
    post = result.scalar_one_or_none()
    
    if not post:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Post not found")
    
    likes_count_result = await db.execute(select(func.count(Like.id)).where(Like.post_id == post.id))
    likes_count = likes_count_result.scalar() or 0
    
    comments_count_result = await db.execute(select(func.count(Comment.id)).where(Comment.post_id == post.id))
    comments_count = comments_count_result.scalar() or 0
    
    return PostResponse(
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
    )

@router.put("/{post_id}", response_model=PostResponse)
async def update_post(
    post_id: int,
    post_data: PostUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(Post).where(Post.id == post_id))
    post = result.scalar_one_or_none()
    
    if not post:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Post not found")
    if post.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to edit this post")
    
    if post_data.title:
        post.title = post_data.title
    if post_data.content:
        post.content = post_data.content
    
    await db.commit()
    await db.refresh(post)
    
    author_result = await db.execute(select(User).where(User.id == post.user_id))
    author = author_result.scalar_one()
    
    return PostResponse(
        id=post.id,
        title=post.title,
        content=post.content,
        created_at=post.created_at,
        updated_at=post.updated_at,
        user_id=post.user_id,
        author=UserResponse(
            id=author.id,
            username=author.username,
            email=author.email,
            first_name=author.first_name,
            last_name=author.last_name,
            avatar_url=author.avatar_url,
            created_at=author.created_at,
            followers_count=0,
            following_count=0
        ),
        sentiment=post.sentiment,
        age_rating=post.age_rating,
        likes_count=0,
        comments_count=0
    )

@router.delete("/{post_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_post(
    post_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(Post).where(Post.id == post_id))
    post = result.scalar_one_or_none()
    
    if not post:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Post not found")
    if post.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to delete this post")
    
    await db.delete(post)
    await db.commit()