from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    port: int = 3000
    ollama_url: str = "http://localhost:11434/api/chat"
    ollama_model: str = "gemma3:1b"

    google_credentials_path: str = "credentials.json"
    google_token_path: str = "token.json"


@lru_cache
def get_settings() -> Settings:
    return Settings()
