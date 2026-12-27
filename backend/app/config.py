"""
TwiggyGenie - Application Configuration
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):

    APP_NAME: str = "TwiggyGenie"
    APP_VERSION: str = "1.0.0"

    DEBUG: bool = True

    HOST: str = "127.0.0.1"
    PORT: int = 8000

    DATABASE_URL: str = "sqlite:///./twiggygenie.db"

    SECRET_KEY: str = "change-this-secret-key-before-deployment"
    ALGORITHM: str = "HS256"

    # JWT token expiry
    TOKEN_EXPIRE_MINUTES: int = 60

    # Delivery configuration
    DEFAULT_DELIVERY_MINUTES: int = 35

    # Gemini AI configuration
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.5-flash"

    # CORS configuration
    ALLOWED_ORIGINS: str = (
        "http://localhost:3000,"
        "http://127.0.0.1:3000"
    )

    @property
    def allowed_origins(self):
        return [
            origin.strip()
            for origin in self.ALLOWED_ORIGINS.split(",")
            if origin.strip()
        ]

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()