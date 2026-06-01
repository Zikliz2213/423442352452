"""
Playlist routes
"""
from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from models import User, Playlist, PlaylistTrack
from schemas import (
    PlaylistCreate, PlaylistUpdate, PlaylistOut, PlaylistDetail,
    AddTrackToPlaylist, TrackInPlaylist, UserBase
)
from auth import get_current_user, get_current_user_optional

router = APIRouter(prefix="/api/playlists", tags=["playlists"])


@router.get("/", response_model=List[PlaylistOut])
async def get_my_playlists(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get current user's playlists"""
    playlists = db.query(Playlist).filter(Playlist.user_id == current_user.id).all()
    result = []
    for p in playlists:
        result.append(PlaylistOut(
            id=p.id,
            name=p.name,
            description=p.description,
            is_public=p.is_public,
            cover_url=p.cover_url,
            created_at=p.created_at,
            track_count=len(p.tracks),
            owner=UserBase.model_validate(p.owner)
        ))
    return result


@router.get("/user/{user_id}", response_model=List[PlaylistOut])
async def get_user_playlists(
    user_id: int,
    current_user: User = Depends(get_current_user_optional),
    db: Session = Depends(get_db)
):
    """Get a user's public playlists (or all if own)"""
    query = db.query(Playlist).filter(Playlist.user_id == user_id)
    
    # Only show public playlists if not the owner
    if not current_user or current_user.id != user_id:
        query = query.filter(Playlist.is_public == True)
    
    playlists = query.all()
    result = []
    for p in playlists:
        result.append(PlaylistOut(
            id=p.id,
            name=p.name,
            description=p.description,
            is_public=p.is_public,
            cover_url=p.cover_url,
            created_at=p.created_at,
            track_count=len(p.tracks),
            owner=UserBase.model_validate(p.owner)
        ))
    return result


@router.post("/", response_model=PlaylistOut)
async def create_playlist(
    data: PlaylistCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create a new playlist"""
    playlist = Playlist(
        user_id=current_user.id,
        name=data.name,
        description=data.description,
        is_public=data.is_public,
        cover_url=data.cover_url,
    )
    db.add(playlist)
    db.commit()
    db.refresh(playlist)
    
    return PlaylistOut(
        id=playlist.id,
        name=playlist.name,
        description=playlist.description,
        is_public=playlist.is_public,
        cover_url=playlist.cover_url,
        created_at=playlist.created_at,
        track_count=0,
        owner=UserBase.model_validate(current_user)
    )


@router.get("/{playlist_id}", response_model=PlaylistDetail)
async def get_playlist(
    playlist_id: int,
    current_user: User = Depends(get_current_user_optional),
    db: Session = Depends(get_db)
):
    """Get playlist with tracks"""
    playlist = db.query(Playlist).filter(Playlist.id == playlist_id).first()
    
    if not playlist:
        raise HTTPException(status_code=404, detail="Playlist not found")
    
    # Check access
    if not playlist.is_public and (not current_user or current_user.id != playlist.user_id):
        raise HTTPException(status_code=403, detail="Access denied")
    
    tracks = []
    for t in playlist.tracks:
        tracks.append(TrackInPlaylist(
            id=t.id,
            track_id=t.track_id,
            track_title=t.track_title,
            track_artist=t.track_artist,
            artwork_url=t.artwork_url,
            duration=t.duration,
            position=t.position,
            added_at=t.added_at
        ))
    
    return PlaylistDetail(
        id=playlist.id,
        name=playlist.name,
        description=playlist.description,
        is_public=playlist.is_public,
        cover_url=playlist.cover_url,
        created_at=playlist.created_at,
        track_count=len(tracks),
        owner=UserBase.model_validate(playlist.owner),
        tracks=tracks
    )


@router.put("/{playlist_id}", response_model=PlaylistOut)
async def update_playlist(
    playlist_id: int,
    data: PlaylistUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update a playlist"""
    playlist = db.query(Playlist).filter(
        Playlist.id == playlist_id,
        Playlist.user_id == current_user.id
    ).first()
    
    if not playlist:
        raise HTTPException(status_code=404, detail="Playlist not found")
    
    if data.name is not None:
        playlist.name = data.name
    if data.description is not None:
        playlist.description = data.description
    if data.is_public is not None:
        playlist.is_public = data.is_public
    if data.cover_url is not None:
        playlist.cover_url = data.cover_url
    
    db.commit()
    db.refresh(playlist)
    
    return PlaylistOut(
        id=playlist.id,
        name=playlist.name,
        description=playlist.description,
        is_public=playlist.is_public,
        cover_url=playlist.cover_url,
        created_at=playlist.created_at,
        track_count=len(playlist.tracks),
        owner=UserBase.model_validate(current_user)
    )


@router.delete("/{playlist_id}")
async def delete_playlist(
    playlist_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete a playlist"""
    playlist = db.query(Playlist).filter(
        Playlist.id == playlist_id,
        Playlist.user_id == current_user.id
    ).first()
    
    if not playlist:
        raise HTTPException(status_code=404, detail="Playlist not found")
    
    db.delete(playlist)
    db.commit()
    
    return {"message": "Playlist deleted"}


@router.post("/{playlist_id}/tracks")
async def add_track_to_playlist(
    playlist_id: int,
    track: AddTrackToPlaylist,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Add a track to a playlist"""
    playlist = db.query(Playlist).filter(
        Playlist.id == playlist_id,
        Playlist.user_id == current_user.id
    ).first()
    
    if not playlist:
        raise HTTPException(status_code=404, detail="Playlist not found")
    
    # Check if track already in playlist
    existing = db.query(PlaylistTrack).filter(
        PlaylistTrack.playlist_id == playlist_id,
        PlaylistTrack.track_id == track.track_id
    ).first()
    
    if existing:
        raise HTTPException(status_code=400, detail="Track already in playlist")
    
    # Get max position
    max_pos = db.query(PlaylistTrack).filter(
        PlaylistTrack.playlist_id == playlist_id
    ).count()
    
    playlist_track = PlaylistTrack(
        playlist_id=playlist_id,
        track_id=track.track_id,
        track_title=track.track_title,
        track_artist=track.track_artist,
        artwork_url=track.artwork_url,
        duration=track.duration,
        position=max_pos
    )
    db.add(playlist_track)
    db.commit()
    
    return {"message": "Track added to playlist"}


@router.delete("/{playlist_id}/tracks/{track_id}")
async def remove_track_from_playlist(
    playlist_id: int,
    track_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Remove a track from a playlist"""
    playlist = db.query(Playlist).filter(
        Playlist.id == playlist_id,
        Playlist.user_id == current_user.id
    ).first()
    
    if not playlist:
        raise HTTPException(status_code=404, detail="Playlist not found")
    
    track = db.query(PlaylistTrack).filter(
        PlaylistTrack.playlist_id == playlist_id,
        PlaylistTrack.track_id == track_id
    ).first()
    
    if not track:
        raise HTTPException(status_code=404, detail="Track not in playlist")
    
    db.delete(track)
    db.commit()
    
    return {"message": "Track removed from playlist"}
