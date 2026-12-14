"""Thin wrappers around OpenAI-compatible cloud APIs (Groq for chat + STT, Gemini for embeddings)."""
from functools import lru_cache

from openai import OpenAI

from app.config import get_settings


@lru_cache
def llm_client() -> OpenAI:
    s = get_settings()
    if not s.llm_api_key:
        raise RuntimeError("LLM_API_KEY is not set. Copy .env.example to .env and add your key.")
    return OpenAI(api_key=s.llm_api_key, base_url=s.llm_base_url)


@lru_cache
def embed_client() -> OpenAI | None:
    s = get_settings()
    if not s.embed_api_key:
        return None
    return OpenAI(api_key=s.embed_api_key, base_url=s.embed_base_url)


def embed(texts: list[str]) -> list[list[float]] | None:
    """Embed texts, or return None when no embeddings provider is configured."""
    client = embed_client()
    if client is None:
        return None
    resp = client.embeddings.create(model=get_settings().embed_model, input=texts)
    return [d.embedding for d in resp.data]


def transcribe(filename: str, audio: bytes) -> str:
    resp = llm_client().audio.transcriptions.create(
        model=get_settings().stt_model, file=(filename, audio)
    )
    return resp.text.strip()
