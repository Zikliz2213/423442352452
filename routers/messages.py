"""
Private messages routes
"""
from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import or_, and_

from database import get_db
from models import User, PrivateMessage, Friendship
from schemas import PrivateMessageCreate, PrivateMessageOut, UserBase
from auth import get_current_user

router = APIRouter(prefix="/api/messages", tags=["messages"])


@router.get("/conversations", response_model=List[UserBase])
async def get_conversations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get list of users with whom current user has conversations"""
    # Get all unique users from messages
    sent = db.query(PrivateMessage.receiver_id).filter(
        PrivateMessage.sender_id == current_user.id
    ).distinct()
    
    received = db.query(PrivateMessage.sender_id).filter(
        PrivateMessage.receiver_id == current_user.id
    ).distinct()
    
    user_ids = set()
    for (uid,) in sent:
        user_ids.add(uid)
    for (uid,) in received:
        user_ids.add(uid)
    
    users = db.query(User).filter(User.id.in_(user_ids)).all()
    return users


@router.get("/{user_id}", response_model=List[PrivateMessageOut])
async def get_messages_with_user(
    user_id: int,
    limit: int = 100,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get messages between current user and another user"""
    other_user = db.query(User).filter(User.id == user_id).first()
    if not other_user:
        raise HTTPException(status_code=404, detail="User not found")
    
    messages = db.query(PrivateMessage).filter(
        or_(
            and_(PrivateMessage.sender_id == current_user.id, PrivateMessage.receiver_id == user_id),
            and_(PrivateMessage.sender_id == user_id, PrivateMessage.receiver_id == current_user.id)
        )
    ).order_by(PrivateMessage.created_at.asc()).limit(limit).all()
    
    # Mark received messages as read
    db.query(PrivateMessage).filter(
        PrivateMessage.sender_id == user_id,
        PrivateMessage.receiver_id == current_user.id,
        PrivateMessage.is_read == False
    ).update({"is_read": True})
    db.commit()
    
    return [
        PrivateMessageOut(
            id=m.id,
            sender=UserBase.model_validate(m.sender),
            receiver=UserBase.model_validate(m.receiver),
            content=m.content,
            track_id=m.track_id,
            track_title=m.track_title,
            track_artist=m.track_artist,
            track_artwork=m.track_artwork,
            track_duration=m.track_duration,
            is_read=m.is_read,
            created_at=m.created_at
        )
        for m in messages
    ]


@router.post("/", response_model=PrivateMessageOut)
async def send_message(
    data: PrivateMessageCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Send a private message"""
    if data.receiver_id == current_user.id:
        raise HTTPException(status_code=400, detail="Cannot message yourself")
    
    receiver = db.query(User).filter(User.id == data.receiver_id).first()
    if not receiver:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Must have content or track
    if not data.content and not data.track_id:
        raise HTTPException(status_code=400, detail="Message must have content or track")
    
    message = PrivateMessage(
        sender_id=current_user.id,
        receiver_id=data.receiver_id,
        content=data.content,
        track_id=data.track_id,
        track_title=data.track_title,
        track_artist=data.track_artist,
        track_artwork=data.track_artwork,
        track_duration=data.track_duration
    )
    db.add(message)
    db.commit()
    db.refresh(message)
    
    return PrivateMessageOut(
        id=message.id,
        sender=UserBase.model_validate(current_user),
        receiver=UserBase.model_validate(receiver),
        content=message.content,
        track_id=message.track_id,
        track_title=message.track_title,
        track_artist=message.track_artist,
        track_artwork=message.track_artwork,
        track_duration=message.track_duration,
        is_read=message.is_read,
        created_at=message.created_at
    )


@router.get("/unread/count")
async def get_unread_count(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get count of unread messages"""
    count = db.query(PrivateMessage).filter(
        PrivateMessage.receiver_id == current_user.id,
        PrivateMessage.is_read == False
    ).count()
    
    return {"count": count}
