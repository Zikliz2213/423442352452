"""
Wall posts routes
"""
from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from models import User, WallPost
from schemas import WallPostCreate, WallPostOut, UserBase
from auth import get_current_user

router = APIRouter(prefix="/api/wall", tags=["wall"])


@router.get("/{user_id}", response_model=List[WallPostOut])
async def get_wall_posts(
    user_id: int,
    limit: int = 50,
    db: Session = Depends(get_db)
):
    """Get wall posts for a user"""
    posts = db.query(WallPost).filter(
        WallPost.user_id == user_id
    ).order_by(WallPost.created_at.desc()).limit(limit).all()
    
    return [
        WallPostOut(
            id=p.id,
            user=UserBase.model_validate(p.user),
            author=UserBase.model_validate(p.author),
            content=p.content,
            track_id=p.track_id,
            track_title=p.track_title,
            track_artist=p.track_artist,
            track_artwork=p.track_artwork,
            track_duration=p.track_duration,
            image_url=p.image_url,
            created_at=p.created_at
        )
        for p in posts
    ]


@router.post("/", response_model=WallPostOut)
async def create_wall_post(
    data: WallPostCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create a wall post"""
    # Check if wall owner exists
    wall_owner = db.query(User).filter(User.id == data.user_id).first()
    if not wall_owner:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Must have content, track, or image
    if not data.content and not data.track_id and not data.image_url:
        raise HTTPException(status_code=400, detail="Post must have content, track, or image")
    
    post = WallPost(
        user_id=data.user_id,
        author_id=current_user.id,
        content=data.content,
        track_id=data.track_id,
        track_title=data.track_title,
        track_artist=data.track_artist,
        track_artwork=data.track_artwork,
        track_duration=data.track_duration,
        image_url=data.image_url
    )
    db.add(post)
    db.commit()
    db.refresh(post)
    
    return WallPostOut(
        id=post.id,
        user=UserBase.model_validate(wall_owner),
        author=UserBase.model_validate(current_user),
        content=post.content,
        track_id=post.track_id,
        track_title=post.track_title,
        track_artist=post.track_artist,
        track_artwork=post.track_artwork,
        track_duration=post.track_duration,
        image_url=post.image_url,
        created_at=post.created_at
    )


@router.delete("/{post_id}")
async def delete_wall_post(
    post_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete a wall post (only author or wall owner can delete)"""
    post = db.query(WallPost).filter(WallPost.id == post_id).first()
    
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    
    # Only author or wall owner can delete
    if post.author_id != current_user.id and post.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Cannot delete this post")
    
    db.delete(post)
    db.commit()
    
    return {"message": "Post deleted"}
