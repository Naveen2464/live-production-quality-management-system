import os
from typing import List, Union
from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    PROJECT_NAME: str = "Live Production & Quality Management System"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api/v1"
    
    # Environment
    ENVIRONMENT: str = "development"
    DEBUG: bool = True
    
    # Security
    SECRET_KEY: str = "nidec-super-secret-key-change-in-production-2026-secure-jwt-token"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 12  # 12 hours
    REQUIRE_AUTHENTICATION: bool = True
    
    # CORS (Strict Allowlist without Wildcards)
    BACKEND_CORS_ORIGINS: List[str] = [
        "http://localhost:5173",
        "http://localhost:3000",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:3000"
    ]
    
    # Rate Limiting
    RATE_LIMIT_PER_MINUTE: int = 120
    UPLOAD_RATE_LIMIT_PER_MINUTE: int = 10
    
    # Database
    POSTGRES_SERVER: str = "localhost"
    POSTGRES_PORT: int = 5432
    POSTGRES_USER: str = "postgres"
    POSTGRES_PASSWORD: str = "postgres"
    POSTGRES_DB: str = "nidec_production_db"
    DATABASE_URL: Union[str, None] = None
    
    # SQLite Fallback (STRICTLY DISALLOWED in production)
    USE_SQLITE_FALLBACK: bool = True
    SQLITE_DB_PATH: str = "sqlite:///./nidec_local.db"

    @property
    def sync_database_url(self) -> str:
        if self.DATABASE_URL:
            return self.DATABASE_URL
        env_url = os.getenv("DATABASE_URL")
        if env_url:
            return env_url
        return f"postgresql+psycopg2://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}@{self.POSTGRES_SERVER}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"

    @model_validator(mode="after")
    def validate_production_security(self) -> "Settings":
        """Strict validation of enterprise security settings in production environment."""
        if self.ENVIRONMENT.lower() == "production":
            insecure_key = "nidec-super-secret-key-change-in-production-2026-secure-jwt-token"
            if not self.SECRET_KEY or self.SECRET_KEY == insecure_key or len(self.SECRET_KEY) < 32:
                raise ValueError(
                    "CRITICAL SECURITY CONFIGURATION ERROR: In production mode, SECRET_KEY must be a "
                    "cryptographically strong secret (minimum 32 characters) loaded via environment."
                )
            if "*" in self.BACKEND_CORS_ORIGINS:
                raise ValueError(
                    "CRITICAL SECURITY CONFIGURATION ERROR: Wildcard '*' CORS origin is strictly prohibited in production."
                )
            if self.POSTGRES_PASSWORD == "postgres":
                raise ValueError(
                    "CRITICAL SECURITY CONFIGURATION ERROR: Default PostgreSQL password 'postgres' is prohibited in production."
                )
            if self.USE_SQLITE_FALLBACK:
                raise ValueError(
                    "CRITICAL SECURITY CONFIGURATION ERROR: USE_SQLITE_FALLBACK must be false in production to prevent silent data divergence."
                )
        return self

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore"
    )


settings = Settings()
