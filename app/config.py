from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
GEMINI_OPENAI_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"


class Settings(BaseSettings):
    """Defaults use Google's Gemini API (free tier) through its OpenAI-compatible endpoint,
    so one GEMINI_API_KEY covers chat, embeddings and speech-to-text. Any OpenAI-compatible
    provider can be swapped in by setting the LLM_* / EMBED_* variables."""
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")

    gemini_api_key: str = ""

    llm_api_key: str = ""            # falls back to GEMINI_API_KEY
    llm_base_url: str = GEMINI_OPENAI_URL
    llm_model: str = "gemini-3.5-flash"        # writes the medical answers
    router_model: str = "gemini-3.5-flash-lite"  # intent routing / extraction (cheap, high quota)
    stt_model: str = "gemini-3.5-flash-lite"     # transcribes audio input

    embed_api_key: str = ""          # falls back to GEMINI_API_KEY; empty everywhere = keyword retrieval only
    embed_base_url: str = GEMINI_OPENAI_URL
    embed_model: str = "gemini-embedding-001"

    @property
    def llm_key(self) -> str:
        return self.llm_api_key or self.gemini_api_key

    @property
    def embed_key(self) -> str:
        return self.embed_api_key or self.gemini_api_key


@lru_cache
def get_settings() -> Settings:
    return Settings()
