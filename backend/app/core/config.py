"""Application configuration loaded from environment variables / .env file.

No secret is ever hardcoded here. `.env.example` documents every variable.
"""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed application settings.

    Field names map to upper-case environment variables
    (e.g. ``DATABASE_URL`` -> ``DATABASE_URL``) case-insensitively.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # --- Application -------------------------------------------------------
    PROJECT_NAME: str = "FinSage AI"
    API_VERSION: str = "0.1.0"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True

    # --- Database ----------------------------------------------------------
    DATABASE_URL: str = "postgresql+psycopg://finsage:finsage@localhost:5432/finsage"
    DATABASE_ECHO: bool = False

    # --- Authentication (used from Phase 3) --------------------------------
    JWT_SECRET_KEY: str = "dev-only-change-me"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    # --- CORS --------------------------------------------------------------
    FRONTEND_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    # --- LLM (optional; deterministic answers work without it) --------------
    LLM_API_KEY: str = ""
    LLM_MODEL: str = "gpt-4o-mini"
    LLM_BASE_URL: str = "https://api.openai.com/v1"
    LLM_TIMEOUT_SECONDS: float = 8.0
    LLM_MAX_TOKENS: int = 300

    # --- Chatbot throttling ------------------------------------------------
    CHAT_RATE_LIMIT_PER_MINUTE: int = 20

    @property
    def cors_origins(self) -> list[str]:
        """Return the allowed CORS origins as a clean list."""
        return [origin.strip() for origin in self.FRONTEND_ORIGINS.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance (read once per process)."""
    return Settings()


settings = get_settings()
