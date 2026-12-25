"""Settings loaded from environment variables (see .env.example)."""
from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    database_url: str = os.getenv("DATABASE_URL", "sqlite:///./finance_buddy.db")
    api_key: str = os.getenv("GEMINI_API_KEY", "")
    base_url: str = os.getenv(
        "GEMINI_BASE_URL", "https://generativelanguage.googleapis.com/v1beta/openai/"
    )
    model: str = os.getenv("MODEL_NAME", "gemini-2.5-flash")
    currency: str = os.getenv("CURRENCY", "EGP")


settings = Settings()
