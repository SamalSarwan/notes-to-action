from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    port: int = 3000
    ollama_url: str = "http://localhost:11434/api/chat"
    ollama_model: str = "gemma3:1b"

    # Postgres DSN, e.g. postgresql+asyncpg://user:pass@localhost:5432/notes_to_action
    database_url: str

    # Web application OAuth client from Google Cloud Console — replaces the
    # old credentials.json file entirely.
    google_client_id: str
    google_client_secret: str
    google_redirect_uri: str

    # Where /api/auth/google/callback sends the browser back to once the
    # exchange is done — the Vite dev server in dev, the backend's own
    # origin in plain-run mode.
    frontend_url: str = "http://localhost:5173"

    # Fernet key encrypting stored Google tokens at rest. Generate with:
    # python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
    token_encryption_key: str


@lru_cache
def get_settings() -> Settings:
    return Settings()
