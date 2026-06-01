"""
User-related routes
"""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from database import get_db
from models import User, Friendship
from schemas import UserBase, UserProfile
from auth import get_current_user, get_current_user_optional

router = APIRouter(prefix="/api/users", tags=["users"])


@router.get("/search", response_model=List[UserBase])
async def search_users(
    q: str = Query(..., min_length=1),
    limit: int = Query(20, ge=1, le=50),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Search users by username"""
    users = db.query(User).filter(
        User.username.ilike(f"%{q}%"),
        User.id != current_user.id
    ).limit(limit).all()
    return users


@router.get("/{user_id}", response_model=UserProfile)
async def get_user(
    user_id: int,
    current_user: Optional[User] = Depends(get_current_user_optional),
    db: Session = Depends(get_db)
):
    """Get user profile by ID"""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    friends_count = db.query(Friendship).filter(
        ((Friendship.user_id == user.id) | (Friendship.friend_id == user.id)),
        Friendship.status == "accepted"
    ).count()
    
    is_owner = current_user and current_user.id == user.id
    
    return UserProfile(
        id=user.id,
        username=user.username,
        email=user.email if is_owner else "hidden",
        avatar_url=user.avatar_url,
        banner_url=user.banner_url,
        bio=user.bio,
        created_at=user.created_at,
        friends_count=friends_count,
        playlists_count=len([p for p in user.playlists if p.is_public or is_owner]),
        favorites_count=len(user.favorites)
    )
