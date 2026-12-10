import os
from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


DEFAULT_INSECURE_SECRET = "rag-document-qa-super-secret-key-change-in-prod"


class Settings(BaseSettings):
    PROJECT_NAME: str = "Interactive Document Q&A System"
    API_V1_STR: str = "/api/v1"
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")
    SECRET_KEY: str = os.getenv("SECRET_KEY", DEFAULT_INSECURE_SECRET)
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 hours
    ALLOWED_ORIGINS: str = os.getenv(
        "ALLOWED_ORIGINS",
        "http://localhost:3000,http://127.0.0.1:3000,http://localhost:5173,http://127.0.0.1:5173",
    )

    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")

    # Base workspace directory
    BASE_DIR: Path = Path(__file__).resolve().parent.parent.parent.parent

    # Document & Vector DB directories
    DOCUMENTS_DIR: Path = BASE_DIR / "documents"
    VECTOR_DB_DIR: Path = BASE_DIR / "vector_db"
    DATABASE_URL: str = f"sqlite:///{BASE_DIR}/sql_app.db"

    MAX_UPLOAD_SIZE_MB: int = 50

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

    @property
    def allowed_origins_list(self) -> List[str]:
        return [o.strip() for o in self.ALLOWED_ORIGINS.split(",") if o.strip()]

    def init_directories(self):
        """Ensure storage directories exist and validate production secrets on startup."""
        self.DOCUMENTS_DIR.mkdir(parents=True, exist_ok=True)
        self.VECTOR_DB_DIR.mkdir(parents=True, exist_ok=True)
        if self.ENVIRONMENT.lower() == "production" and (
            not self.SECRET_KEY or self.SECRET_KEY == DEFAULT_INSECURE_SECRET
        ):
            raise RuntimeError("SECRET_KEY must be set to a strong unique secret in production.")


settings = Settings()
settings.init_directories()
