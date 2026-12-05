"""Backend configuration loaded from environment variables."""

from __future__ import annotations

import os
from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(BASE_DIR)

# Load .env from project root or backend directory if present
load_dotenv(os.path.join(PROJECT_ROOT, ".env"))
load_dotenv(os.path.join(BASE_DIR, ".env"))


class Config:
    """Application configuration with safe local defaults."""

    SECRET_KEY: str = os.environ.get("SECRET_KEY", "dev-only-local-secret-change-me")
    JWT_EXPIRY_HOURS: int = int(os.environ.get("JWT_EXPIRY_HOURS", "24"))

    _default_db = os.path.join(BASE_DIR, "crop_yield.db")
    _env_db = os.environ.get("DATABASE_PATH")
    DATABASE_PATH: str = (
        _env_db
        if _env_db and os.path.isabs(_env_db)
        else (os.path.join(BASE_DIR, _env_db) if _env_db else _default_db)
    )

    _default_model = os.path.join(PROJECT_ROOT, "ml", "saved_model", "crop_yield_model.joblib")
    _env_model = os.environ.get("MODEL_PATH")
    MODEL_PATH: str = (
        _env_model
        if _env_model and os.path.isabs(_env_model)
        else (os.path.abspath(os.path.join(BASE_DIR, _env_model)) if _env_model else _default_model)
    )

    METADATA_PATH: str = os.path.join(
        os.path.dirname(MODEL_PATH), "metadata.json"
    )

    CORS_ORIGINS: str = os.environ.get("CORS_ORIGINS", "*")
    HOST: str = os.environ.get("HOST", "0.0.0.0")
    PORT: int = int(os.environ.get("PORT", "5001"))
    DEBUG: bool = os.environ.get("FLASK_DEBUG", "0") == "1"
