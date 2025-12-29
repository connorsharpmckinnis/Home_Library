"""Configuration settings for the Home Library system."""

import os
from dotenv import load_dotenv
from pathlib import Path

load_dotenv()

# Base directory
BASE_DIR = Path(__file__).parent

# Database settings
DATABASE_PATH = BASE_DIR / "library.db"

# Server settings
HOST = "0.0.0.0"
PORT = 8000

# File upload settings
UPLOAD_DIR = BASE_DIR / "uploads"
COVER_IMAGES_DIR = UPLOAD_DIR / "covers"

# Create directories if they don't exist
UPLOAD_DIR.mkdir(exist_ok=True)
COVER_IMAGES_DIR.mkdir(exist_ok=True)

# API settings (for future integration)
GOOGLE_BOOKS_API_KEY = os.getenv("GOOGLE_BOOKS_API_KEY")
OPEN_LIBRARY_API_URL = "https://openlibrary.org/api"

# AI settings (for future integration)
AI_MODEL = None  # Set this when ready to use AI for book recognition
