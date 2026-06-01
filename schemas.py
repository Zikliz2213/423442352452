"""
Pydantic schemas for request/response validation
"""
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, EmailStr, Field


# ===== Auth Schemas =====
class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    email: EmailStr
    password: str = Field(..., min_length=6)


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class TokenData(BaseModel):
    user_id: Optional[int] = None


# ===== User Schemas =====
class UserBase(BaseModel):
    id: int
    username: str
    avatar_url: Optional[str] = None
    banner_url: Optional[str] = None
    bio: Optional[str] = None

    class Config:
        from_attributes = True


class UserProfile(UserBase):
    email: str
    created_at: datetime
    friends_count: int = 0
    playlists_count: int = 0
    favorites_count: int = 0


class UserUpdate(BaseModel):
    username: Optional[str] = Field(None, min_length=3, max_length=50)
    bio: Optional[str] = Field(None, max_length=500)
    avatar_url: Optional[str] = None
    banner_url: Optional[str] = None


# ===== Track Schemas =====
class TrackBase(BaseModel):
    track_id: int
    track_title: str
    track_artist: str
    artwork_url: Optional[str] = None
    duration: int = 0


class TrackInPlaylist(TrackBase):
    id: int
    position: int
    added_at: datetime

    class Config:
        from_attributes = True


class FavoriteTrackOut(TrackBase):
    id: int
    added_at: datetime

    class Config:
        from_attributes = True


# ===== Playlist Schemas =====
class PlaylistCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = None
    is_public: bool = True
    cover_url: Optional[str] = None


class PlaylistUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = None
    is_public: Optional[bool] = None
    cover_url: Optional[str] = None


class PlaylistOut(BaseModel):
    id: int
    name: str
    description: Optional[str]
    is_public: bool
    cover_url: Optional[str] = None
    created_at: datetime
    track_count: int = 0
    owner: UserBase

    class Config:
        from_attributes = True


class PlaylistDetail(PlaylistOut):
    tracks: List[TrackInPlaylist] = []


class AddTrackToPlaylist(TrackBase):
    pass


# ===== Friendship Schemas =====
class FriendshipOut(BaseModel):
    id: int
    user: UserBase
    friend: UserBase
    status: str
    created_at: datetime

    class Config:
        from_attributes = True


class FriendRequest(BaseModel):
    friend_id: int


# ===== Chat Schemas =====
class ChatMessageCreate(BaseModel):
    content: Optional[str] = Field(None, max_length=1000)
    track_id: Optional[int] = None
    track_title: Optional[str] = None
    track_artist: Optional[str] = None
    track_artwork: Optional[str] = None
    track_duration: Optional[int] = None


class ChatMessageOut(BaseModel):
    id: int
    content: Optional[str]
    track_id: Optional[int]
    track_title: Optional[str]
    track_artist: Optional[str]
    track_artwork: Optional[str]
    track_duration: Optional[int]
    created_at: datetime
    user: UserBase

    class Config:
        from_attributes = True


# ===== Private Message Schemas =====
class PrivateMessageCreate(BaseModel):
    receiver_id: int
    content: Optional[str] = Field(None, max_length=1000)
    track_id: Optional[int] = None
    track_title: Optional[str] = None
    track_artist: Optional[str] = None
    track_artwork: Optional[str] = None
    track_duration: Optional[int] = None


class PrivateMessageOut(BaseModel):
    id: int
    sender: UserBase
    receiver: UserBase
    content: Optional[str]
    track_id: Optional[int]
    track_title: Optional[str]
    track_artist: Optional[str]
    track_artwork: Optional[str]
    track_duration: Optional[int]
    is_read: bool
    created_at: datetime

    class Config:
        from_attributes = True


# ===== Wall Post Schemas =====
class WallPostCreate(BaseModel):
    user_id: int  # Whose wall to post on
    content: Optional[str] = Field(None, max_length=1000)
    track_id: Optional[int] = None
    track_title: Optional[str] = None
    track_artist: Optional[str] = None
    track_artwork: Optional[str] = None
    track_duration: Optional[int] = None
    image_url: Optional[str] = None


class WallPostOut(BaseModel):
    id: int
    user: UserBase  # Wall owner
    author: UserBase  # Post author
    content: Optional[str]
    track_id: Optional[int]
    track_title: Optional[str]
    track_artist: Optional[str]
    track_artwork: Optional[str]
    track_duration: Optional[int]
    image_url: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


# ===== Music Search Schemas =====
class TrackSearchResult(BaseModel):
    id: int
    title: str
    artist: str
    artwork_url: Optional[str]
    duration: int
    permalink_url: Optional[str]
    playback_count: Optional[int]
    likes_count: Optional[int]
    streamable: bool
    genre: Optional[str]
