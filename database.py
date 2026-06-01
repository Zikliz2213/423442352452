"""
Database setup with SQLAlchemy
"""
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

from config import DATABASE_URL

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
    echo=False
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    """Dependency for FastAPI routes"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def _migrate_sqlite_columns():
    """Add new columns to existing SQLite tables."""
    if not DATABASE_URL.startswith("sqlite"):
        return
    import sqlite3
    db_path = DATABASE_URL.replace("sqlite:///", "")
    conn = sqlite3.connect(db_path)
    try:
        cursor = conn.cursor()
        cursor.execute("PRAGMA table_info(users)")
        cols = {row[1] for row in cursor.fetchall()}
        if "banner_url" not in cols:
            cursor.execute("ALTER TABLE users ADD COLUMN banner_url VARCHAR(500)")
        # Widen avatar/banner storage for uploaded images (SQLite rebuild via temp table not needed — TEXT accepts long values once column exists)
        cursor.execute("PRAGMA table_info(wall_posts)")
        wall_cols = {row[1] for row in cursor.fetchall()}
        if "image_url" not in wall_cols:
            cursor.execute("ALTER TABLE wall_posts ADD COLUMN image_url TEXT")
        cursor.execute("PRAGMA table_info(playlists)")
        pl_cols = {row[1] for row in cursor.fetchall()}
        if "cover_url" not in pl_cols:
            cursor.execute("ALTER TABLE playlists ADD COLUMN cover_url TEXT")
        conn.commit()
    finally:
        conn.close()


def init_db():
    """Initialize database tables"""
    from models import User, Friendship, Playlist, PlaylistTrack, FavoriteTrack, ChatMessage, PrivateMessage, WallPost
    Base.metadata.create_all(bind=engine)
    _migrate_sqlite_columns()
