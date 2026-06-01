"""
Favorite tracks routes
"""
from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from models import User, FavoriteTrack
from schemas import FavoriteTrackOut, TrackBase
from auth import get_current_user

router = APIRouter(prefix="/api/favorites", tags=["favorites"])


@router.get("/", response_model=List[FavoriteTrackOut])
async def get_favorites(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get current user's favorite tracks"""
    favorites = db.query(FavoriteTrack).filter(
        FavoriteTrack.user_id == current_user.id
    ).order_by(FavoriteTrack.added_at.desc()).all()
    
    return [
        FavoriteTrackOut(
            id=f.id,
            track_id=f.track_id,
            track_title=f.track_title,
            track_artist=f.track_artist,
            artwork_url=f.artwork_url,
            duration=f.duration,
            added_at=f.added_at
        )
        for f in favorites
    ]


@router.get("/user/{user_id}", response_model=List[FavoriteTrackOut])
async def get_user_favorites(
    user_id: int,
    db: Session = Depends(get_db)
):
    """Get a user's favorite tracks"""
    favorites = db.query(FavoriteTrack).filter(
        FavoriteTrack.user_id == user_id
    ).order_by(FavoriteTrack.added_at.desc()).all()
    
    return [
        FavoriteTrackOut(
            id=f.id,
            track_id=f.track_id,
            track_title=f.track_title,
            track_artist=f.track_artist,
            artwork_url=f.artwork_url,
            duration=f.duration,
            added_at=f.added_at
        )
        for f in favorites
    ]


@router.post("/")
async def add_favorite(
    track: TrackBase,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Add a track to favorites"""
    # Check if already favorited
    existing = db.query(FavoriteTrack).filter(
        FavoriteTrack.user_id == current_user.id,
        FavoriteTrack.track_id == track.track_id
    ).first()
    
    if existing:
        raise HTTPException(status_code=400, detail="Track already in favorites")
    
    favorite = FavoriteTrack(
        user_id=current_user.id,
        track_id=track.track_id,
        track_title=track.track_title,
        track_artist=track.track_artist,
        artwork_url=track.artwork_url,
        duration=track.duration
    )
    db.add(favorite)
    db.commit()
    
    return {"message": "Track added to favorites", "id": favorite.id}


@router.delete("/{track_id}")
async def remove_favorite(
    track_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Remove a track from favorites"""
    favorite = db.query(FavoriteTrack).filter(
        FavoriteTrack.user_id == current_user.id,
        FavoriteTrack.track_id == track_id
    ).first()
    
    if not favorite:
        raise HTTPException(status_code=404, detail="Track not in favorites")
    
    db.delete(favorite)
    db.commit()
    
    return {"message": "Track removed from favorites"}


@router.get("/check/{track_id}")
async def check_favorite(
    track_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Check if a track is in favorites"""
    favorite = db.query(FavoriteTrack).filter(
        FavoriteTrack.user_id == current_user.id,
        FavoriteTrack.track_id == track_id
    ).first()
    
    return {"is_favorite": favorite is not None}
