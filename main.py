"""
67 Music — Social Music Platform
FastAPI main application with WebSocket chat
"""
import os
import json
import logging
from datetime import datetime
from typing import Dict, Set
from pathlib import Path

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Query, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from config import APP_NAME, DEBUG
from database import get_db, init_db, SessionLocal
from models import User, ChatMessage, PrivateMessage
from auth import get_user_from_token

# Import routers
from routers import auth, users, friends, playlists, favorites, music, wall, messages

# Logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("67-music")

# Create FastAPI app
app = FastAPI(title=APP_NAME, debug=DEBUG)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled error: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"detail": str(exc)}
    )

# Include routers
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(friends.router)
app.include_router(playlists.router)
app.include_router(favorites.router)
app.include_router(music.router)
app.include_router(wall.router)
app.include_router(messages.router)


# ===== WebSocket Chat Manager =====
class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[int, WebSocket] = {}
        self.user_info: Dict[int, dict] = {}
        # Private chat connections: {user_id: {other_user_id: websocket}}
        self.private_connections: Dict[int, Dict[int, WebSocket]] = {}

    async def connect(self, websocket: WebSocket, user: User):
        await websocket.accept()
        self.active_connections[user.id] = websocket
        self.user_info[user.id] = {
            "id": user.id,
            "username": user.username,
            "avatar_url": user.avatar_url
        }
        await self.broadcast_system(f"{user.username} joined the chat")
        await self.broadcast_user_list()

    def disconnect(self, user_id: int):
        if user_id in self.active_connections:
            username = self.user_info.get(user_id, {}).get("username", "Unknown")
            del self.active_connections[user_id]
            if user_id in self.user_info:
                del self.user_info[user_id]
            return username
        return None

    async def broadcast_message(self, message: dict):
        data = json.dumps({"type": "message", "data": message})
        disconnected = []
        for user_id, connection in self.active_connections.items():
            try:
                await connection.send_text(data)
            except:
                disconnected.append(user_id)
        for uid in disconnected:
            self.disconnect(uid)

    async def broadcast_system(self, text: str):
        data = json.dumps({
            "type": "system",
            "data": {"content": text, "timestamp": datetime.utcnow().isoformat()}
        })
        disconnected = []
        for user_id, connection in self.active_connections.items():
            try:
                await connection.send_text(data)
            except:
                disconnected.append(user_id)
        for uid in disconnected:
            self.disconnect(uid)

    async def broadcast_user_list(self):
        users = list(self.user_info.values())
        data = json.dumps({"type": "users", "data": users})
        disconnected = []
        for user_id, connection in self.active_connections.items():
            try:
                await connection.send_text(data)
            except:
                disconnected.append(user_id)
        for uid in disconnected:
            self.disconnect(uid)

    def get_online_users(self) -> list:
        return list(self.user_info.values())
    
    def is_online(self, user_id: int) -> bool:
        return user_id in self.active_connections

    async def send_to_user(self, user_id: int, message: dict):
        """Send message to specific user if online (global or private chat)."""
        payload = json.dumps(message)
        if user_id in self.active_connections:
            try:
                await self.active_connections[user_id].send_text(payload)
                return True
            except:
                pass
        for ws in self.private_connections.get(user_id, {}).values():
            try:
                await ws.send_text(payload)
                return True
            except:
                pass
        return False


manager = ConnectionManager()


@app.websocket("/ws/chat")
async def websocket_chat(
    websocket: WebSocket,
    token: str = Query(...)
):
    """WebSocket endpoint for global chat"""
    db = SessionLocal()
    user = None
    try:
        user = get_user_from_token(token, db)
        if not user:
            await websocket.close(code=4001, reason="Invalid token")
            return

        await manager.connect(websocket, user)

        # Send recent messages
        recent_messages = db.query(ChatMessage).order_by(
            ChatMessage.created_at.desc()
        ).limit(50).all()
        recent_messages.reverse()

        for msg in recent_messages:
            await websocket.send_text(json.dumps({
                "type": "message",
                "data": {
                    "id": msg.id,
                    "content": msg.content,
                    "track_id": msg.track_id,
                    "track_title": msg.track_title,
                    "track_artist": msg.track_artist,
                    "track_artwork": msg.track_artwork,
                    "track_duration": msg.track_duration,
                    "created_at": msg.created_at.isoformat(),
                    "user": {
                        "id": msg.user.id,
                        "username": msg.user.username,
                        "avatar_url": msg.user.avatar_url
                    }
                }
            }))

        while True:
            data = await websocket.receive_text()
            message_data = json.loads(data)

            if message_data.get("type") == "message":
                content = message_data.get("content", "").strip() if message_data.get("content") else None
                track = message_data.get("track")
                
                # Must have content or track
                if not content and not track:
                    continue
                
                chat_msg = ChatMessage(
                    user_id=user.id,
                    content=content,
                    track_id=track.get("id") if track else None,
                    track_title=track.get("title") if track else None,
                    track_artist=track.get("artist") if track else None,
                    track_artwork=track.get("artwork_url") if track else None,
                    track_duration=track.get("duration") if track else None
                )
                db.add(chat_msg)
                db.commit()
                db.refresh(chat_msg)

                await manager.broadcast_message({
                    "id": chat_msg.id,
                    "content": chat_msg.content,
                    "track_id": chat_msg.track_id,
                    "track_title": chat_msg.track_title,
                    "track_artist": chat_msg.track_artist,
                    "track_artwork": chat_msg.track_artwork,
                    "track_duration": chat_msg.track_duration,
                    "created_at": chat_msg.created_at.isoformat(),
                    "user": {
                        "id": user.id,
                        "username": user.username,
                        "avatar_url": user.avatar_url
                    }
                })

    except WebSocketDisconnect:
        if user:
            username = manager.disconnect(user.id)
            if username:
                await manager.broadcast_system(f"{username} left the chat")
                await manager.broadcast_user_list()
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        if user:
            manager.disconnect(user.id)
    finally:
        db.close()


@app.websocket("/ws/private/{other_user_id}")
async def websocket_private_chat(
    websocket: WebSocket,
    other_user_id: int,
    token: str = Query(...)
):
    """WebSocket endpoint for private chat"""
    db = SessionLocal()
    user = None
    try:
        user = get_user_from_token(token, db)
        if not user:
            await websocket.close(code=4001, reason="Invalid token")
            return

        other_user = db.query(User).filter(User.id == other_user_id).first()
        if not other_user:
            await websocket.close(code=4004, reason="User not found")
            return

        await websocket.accept()

        if user.id not in manager.private_connections:
            manager.private_connections[user.id] = {}
        manager.private_connections[user.id][other_user_id] = websocket

        # Send recent messages
        from sqlalchemy import or_, and_
        recent = db.query(PrivateMessage).filter(
            or_(
                and_(PrivateMessage.sender_id == user.id, PrivateMessage.receiver_id == other_user_id),
                and_(PrivateMessage.sender_id == other_user_id, PrivateMessage.receiver_id == user.id)
            )
        ).order_by(PrivateMessage.created_at.desc()).limit(50).all()
        recent.reverse()

        for msg in recent:
            await websocket.send_text(json.dumps({
                "type": "message",
                "data": {
                    "id": msg.id,
                    "content": msg.content,
                    "track_id": msg.track_id,
                    "track_title": msg.track_title,
                    "track_artist": msg.track_artist,
                    "track_artwork": msg.track_artwork,
                    "track_duration": msg.track_duration,
                    "sender_id": msg.sender_id,
                    "created_at": msg.created_at.isoformat()
                }
            }))

        # Mark as read
        db.query(PrivateMessage).filter(
            PrivateMessage.sender_id == other_user_id,
            PrivateMessage.receiver_id == user.id,
            PrivateMessage.is_read == False
        ).update({"is_read": True})
        db.commit()

        while True:
            data = await websocket.receive_text()
            message_data = json.loads(data)

            if message_data.get("type") == "message":
                content = message_data.get("content", "").strip() if message_data.get("content") else None
                track = message_data.get("track")
                
                if not content and not track:
                    continue
                
                pm = PrivateMessage(
                    sender_id=user.id,
                    receiver_id=other_user_id,
                    content=content,
                    track_id=track.get("id") if track else None,
                    track_title=track.get("title") if track else None,
                    track_artist=track.get("artist") if track else None,
                    track_artwork=track.get("artwork_url") if track else None,
                    track_duration=track.get("duration") if track else None
                )
                db.add(pm)
                db.commit()
                db.refresh(pm)

                msg_data = {
                    "type": "private_message",
                    "data": {
                        "id": pm.id,
                        "content": pm.content,
                        "track_id": pm.track_id,
                        "track_title": pm.track_title,
                        "track_artist": pm.track_artist,
                        "track_artwork": pm.track_artwork,
                        "track_duration": pm.track_duration,
                        "sender_id": pm.sender_id,
                        "created_at": pm.created_at.isoformat()
                    }
                }

                # Send to self
                await websocket.send_text(json.dumps(msg_data))
                
                # Try to send to other user if online
                await manager.send_to_user(other_user_id, msg_data)

    except WebSocketDisconnect:
        if user:
            priv = manager.private_connections.get(user.id, {})
            priv.pop(other_user_id, None)
            if not priv:
                manager.private_connections.pop(user.id, None)
    except Exception as e:
        logger.error(f"Private chat error: {e}")
    finally:
        db.close()


@app.get("/api/chat/online")
async def get_online_users():
    return {"users": manager.get_online_users(), "count": len(manager.active_connections)}


@app.get("/api/health")
async def health_check():
    return {"status": "ok", "app": APP_NAME}


# Static Files
static_dir = Path(__file__).parent / "static"
static_dir.mkdir(exist_ok=True)

app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")


@app.get("/")
async def root():
    return FileResponse(str(static_dir / "index.html"))


@app.on_event("startup")
async def startup():
    logger.info("Initializing database...")
    init_db()
    logger.info("Database initialized")
    
    try:
        import soundcloud
        cid = await soundcloud.get_client_id()
        logger.info(f"SoundCloud client_id ready: {cid[:8]}...")
    except Exception as e:
        logger.warning(f"Could not generate SoundCloud client_id: {e}")


if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run("main:app", host="0.0.0.0", port=port, reload=DEBUG)
