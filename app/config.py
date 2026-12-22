"""
Application configuration.

All sensitive values (API keys, DB passwords) are read from environment
variables so that no credentials ever appear in the source code
(Submission Guideline: "Ensure that API keys, passwords, and other
sensitive credentials are not included in the submitted source code").
"""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


def _int(name: str, default: int) -> int:
    try:
        return int(os.environ.get(name, default))
    except ValueError:
        return default


class Config:
    # --- Web application ---
    APP_HOST = os.environ.get("APP_HOST", "127.0.0.1")
    APP_PORT = _int("APP_PORT", 8000)
    SECRET_KEY = os.environ.get("SECRET_KEY", "")

    # --- LLM (OpenAI-compatible API or locally hosted model) ---
    # Works with OpenAI, Groq, Together, Ollama (local), vLLM, etc.
    LLM_API_KEY = os.environ.get("LLM_API_KEY", "")
    LLM_BASE_URL = os.environ.get("LLM_BASE_URL", "https://api.openai.com/v1")
    LLM_MODEL = os.environ.get("LLM_MODEL", "gpt-4o-mini")
    LLM_TIMEOUT = _int("LLM_TIMEOUT", 45)

    # --- PostgreSQL ---
    PG_HOST = os.environ.get("PG_HOST", "127.0.0.1")
    PG_PORT = _int("PG_PORT", 5432)
    PG_DB = os.environ.get("PG_DB", "agentic_ai_db")
    PG_USER = os.environ.get("PG_USER", "agentic_app")
    PG_PASSWORD = os.environ.get("PG_PASSWORD", "")

    # --- Agent behaviour ---
    AGENT_MAX_STEPS = _int("AGENT_MAX_STEPS", 6)

    @classmethod
    def masked(cls) -> dict:
        """Configuration view safe for logging / display (secrets masked)."""
        return {
            "app": f"{cls.APP_HOST}:{cls.APP_PORT}",
            "llm_base_url": cls.LLM_BASE_URL,
            "llm_model": cls.LLM_MODEL,
            "llm_api_key": ("set" if cls.LLM_API_KEY else "not set (offline fallback)"),
            "postgres": f"{cls.PG_USER}@{cls.PG_HOST}:{cls.PG_PORT}/{cls.PG_DB}",
            "postgres_password": ("set" if cls.PG_PASSWORD else "not set"),
            "agent_max_steps": cls.AGENT_MAX_STEPS,
        }
