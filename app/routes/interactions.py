from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, desc
from sqlalchemy.orm import selectinload
from app.database import get_db
from app.models import User, Post, Like, Comment
from app.schemas import CommentCreate, CommentResponse, LikeResponse, UserResponse
from app.auth import get_current_user

router = APIRouter(prefix="/interactions", tags=["Interactions"])

@router.post("/like/{post_id}", response_model=LikeResponse)
async def like_post(
    post_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    post_result = await db.execute(select(Post).where(Post.id == post_id))
    if not post_result.scalar_one_or_none():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Post not found")
    
    existing = await db.execute(
        select(Like).where(Like.user_id == current_user.id, Like.post_id == post_id)
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Already liked")
    
    new_like = Like(user_id=current_user.id, post_id=post_id)
    db.add(new_like)
    await db.commit()
    await db.refresh(new_like)
    
    return LikeResponse(**new_like.__dict__)

@router.delete("/like/{post_id}", status_code=status.HTTP_204_NO_CONTENT)
async def unlike_post(
    post_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(Like).where(Like.user_id == current_user.id, Like.post_id == post_id)
    )
    like = result.scalar_one_or_none()
    
    if not like:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Like not found")
    
    await db.delete(like)
    await db.commit()

@router.post("/comment/{post_id}", response_model=CommentResponse, status_code=status.HTTP_201_CREATED)
async def add_comment(
    post_id: int,
    comment_data: CommentCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    post_result = await db.execute(select(Post).where(Post.id == post_id))
    if not post_result.scalar_one_or_none():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Post not found")
    
    new_comment = Comment(
        content=comment_data.content,
        user_id=current_user.id,
        post_id=post_id
    )
    
    db.add(new_comment)
    await db.commit()
    await db.refresh(new_comment)
    
    author_result = await db.execute(select(User).where(User.id == current_user.id))
    author = author_result.scalar_one()
    
    return CommentResponse(
        id=new_comment.id,
        content=new_comment.content,
        created_at=new_comment.created_at,
        user_id=new_comment.user_id,
        post_id=new_comment.post_id,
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
        )
    )

@router.get("/comments/{post_id}", response_model=list[CommentResponse])
async def get_comments(post_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Comment)
        .options(selectinload(Comment.author))
        .where(Comment.post_id == post_id)
        .order_by(desc(Comment.created_at))
    )
    comments = result.scalars().all()
    
    comments_response = []
    for comment in comments:
        comments_response.append(CommentResponse(
            id=comment.id,
            content=comment.content,
            created_at=comment.created_at,
            user_id=comment.user_id,
            post_id=comment.post_id,
            author=UserResponse(
                id=comment.author.id,
                username=comment.author.username,
                email=comment.author.email,
                first_name=comment.author.first_name,
                last_name=comment.author.last_name,
                avatar_url=comment.author.avatar_url,
                created_at=comment.author.created_at,
                followers_count=0,
                following_count=0
            )
        ))
    
    return comments_response

@router.delete("/comment/{comment_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_comment(
    comment_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(Comment).where(Comment.id == comment_id))
    comment = result.scalar_one_or_none()
    
    if not comment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Comment not found")
    if comment.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized")
    
    await db.delete(comment)
    await db.commit()