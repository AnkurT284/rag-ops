from pydantic_settings import BaseSettings
from pydantic_settings import SettingsConfigDict
from typing import Optional


class Settings(BaseSettings):
    # Database
    DATABASE_URL: str

    # Redis
    REDIS_URL: str

    # ChromaDB
    CHROMA_HOST: str
    CHROMA_PORT: int

    # Ollama
    OLLAMA_HOST: str
    OLLAMA_MODEL: str = "phi3"
    OLLAMA_API_KEY: Optional[str] = None

    # App
    API_PORT: int = 8000

    model_config = SettingsConfigDict(
        env_file=".env",
        case_sensitive=True,
        extra="ignore",
    )


settings = Settings()
