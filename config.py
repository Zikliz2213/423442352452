"""
Configuration settings for 67 Music
"""
import os
from pathlib import Path

# Base directory
BASE_DIR = Path(__file__).parent

# Database
DATA_DIR = Path(os.environ.get("DATA_DIR", BASE_DIR / "data"))
DATA_DIR.mkdir(exist_ok=True)
DATABASE_URL = f"sqlite:///{DATA_DIR}/music.db"

# JWT Settings
SECRET_KEY = os.environ.get("SECRET_KEY", "67-music-super-secret-key-change-in-production-min32chars")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24 * 7  # 7 days

# App settings
APP_NAME = "67 Music"
DEBUG = os.environ.get("DEBUG", "false").lower() == "true"

# Optional: set SOUNDCLOUD_CLIENT_ID env var if auto-scraping fails
SOUNDCLOUD_CLIENT_ID = os.environ.get("SOUNDCLOUD_CLIENT_ID", "").strip() or None
