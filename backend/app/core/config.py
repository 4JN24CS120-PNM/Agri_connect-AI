import os
from typing import List, Union
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import AnyHttpUrl, field_validator

BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DEFAULT_DB_FILE = os.path.join(BACKEND_DIR, "agriconnect.db")
DEFAULT_DB_URL = f"sqlite:///{DEFAULT_DB_FILE.replace(os.sep, '/')}"

class Settings(BaseSettings):
    PROJECT_NAME: str = "AgriConnect AI"
    ENVIRONMENT: str = "development"
    SECRET_KEY: str = "agriconnect-insecure-secret-key-change-in-production-demo-mode-12345"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 hours

    # Database
    DATABASE_URL: str = DEFAULT_DB_URL

    # CORS
    CORS_ORIGINS: List[str] = [
        "http://localhost:5173",
        "http://localhost:3000",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:3000",
        "*"
    ]

    # AI Configuration (Keyless Local Ollama)
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "qwen2.5:3b"
    OLLAMA_TIMEOUT_SECONDS: int = 60
    AI_PROVIDER: str = "ollama"

    # Order & Trading Workflows
    ORDER_CONFIRMATION_HOURS: int = 24

    # External APIs
    AGMARKNET_API_KEY: str = ""
    DATA_GOV_IN_API_KEY: str = ""

    # Cashfree Payment Gateway Configuration (loaded strictly from environment / .env)
    CASHFREE_APP_ID: str = ""
    CASHFREE_SECRET_KEY: str = ""
    CASHFREE_ENV: str = "SANDBOX"  # SANDBOX | PRODUCTION
    CASHFREE_API_VERSION: str = "2026-01-01"
    CASHFREE_WEBHOOK_SECRET: str = ""  # Optional override; defaults to CASHFREE_SECRET_KEY
    CASHFREE_PLATFORM_COMMISSION_PERCENT: float = 2.5
    CASHFREE_BUYER_PLATFORM_FEE_PERCENT: float = 0.0
    FRONTEND_BASE_URL: str = "http://127.0.0.1:5173"
    BACKEND_PUBLIC_URL: str = "http://127.0.0.1:8000"

    # Uploads & Private Protected Document Storage
    UPLOAD_DIR: str = "./uploads"
    PRIVATE_STORAGE_DIR: str = os.path.join(BACKEND_DIR, "private_storage")
    ADMIN_PROVISIONING_CODE: str = ""  # Optional restricted provisioning code controlled by project owner

    model_config = SettingsConfigDict(
        env_file=os.path.join(BACKEND_DIR, ".env"),
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="allow"
    )

settings = Settings()
