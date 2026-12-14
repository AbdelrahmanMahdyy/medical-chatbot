from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")

    # Any OpenAI-compatible chat endpoint (Groq by default).
    llm_api_key: str = ""
    llm_base_url: str = "https://api.groq.com/openai/v1"
    llm_model: str = "llama-3.3-70b-versatile"
    stt_model: str = "whisper-large-v3"

    # Any OpenAI-compatible embeddings endpoint (Gemini by default). Optional.
    embed_api_key: str = ""
    embed_base_url: str = "https://generativelanguage.googleapis.com/v1beta/openai/"
    embed_model: str = "gemini-embedding-001"


@lru_cache
def get_settings() -> Settings:
    return Settings()
