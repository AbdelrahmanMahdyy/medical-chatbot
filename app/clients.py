"""Thin wrappers around OpenAI-compatible cloud APIs (Gemini by default)."""
import base64
import logging
import time
from functools import lru_cache

from openai import OpenAI, RateLimitError

from app.config import get_settings

log = logging.getLogger(__name__)


@lru_cache
def llm_client() -> OpenAI:
    s = get_settings()
    if not s.llm_key:
        raise RuntimeError("No API key set. Copy .env.example to .env and add GEMINI_API_KEY.")
    return OpenAI(api_key=s.llm_key, base_url=s.llm_base_url, max_retries=2)


@lru_cache
def embed_client() -> OpenAI | None:
    s = get_settings()
    return OpenAI(api_key=s.embed_key, base_url=s.embed_base_url, max_retries=1) if s.embed_key else None


def complete(system: str, messages: list[dict], model: str | None = None, temperature: float = 0.3) -> str:
    """One chat completion. Retries once on a free-tier rate limit."""
    kwargs = dict(model=model or get_settings().llm_model,
                  messages=[{"role": "system", "content": system}, *messages], temperature=temperature)
    try:
        resp = llm_client().chat.completions.create(**kwargs)
    except RateLimitError:
        log.warning("Rate limited on %s, retrying in 5s", kwargs["model"])
        time.sleep(5)
        resp = llm_client().chat.completions.create(**kwargs)
    return resp.choices[0].message.content or ""


def embed(texts: list[str]) -> list[list[float]] | None:
    """Embed texts, or return None when no embeddings provider is configured."""
    client = embed_client()
    if client is None:
        return None
    resp = client.embeddings.create(model=get_settings().embed_model, input=texts)
    return [d.embedding for d in resp.data]


AUDIO_FORMATS = {"wav": "wav", "mp3": "mp3", "mpeg": "mp3"}
TRANSCRIBE_PROMPT = (
    "Transcribe this audio exactly as spoken. It is in Arabic (any dialect) or English. "
    "Keep Arabic in Arabic script; do not translate. Output only the transcript, nothing else. "
    "If there is no speech, output nothing."
)


def transcribe(filename: str, audio: bytes) -> str:
    """Speech-to-text by sending the audio to a multimodal model (WAV or MP3)."""
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else "wav"
    fmt = AUDIO_FORMATS.get(ext)
    if fmt is None:
        raise ValueError(f"Unsupported audio format '{ext}'. Send WAV or MP3.")
    content = [
        {"type": "text", "text": TRANSCRIBE_PROMPT},
        {"type": "input_audio", "input_audio": {"data": base64.b64encode(audio).decode(), "format": fmt}},
    ]
    resp = llm_client().chat.completions.create(
        model=get_settings().stt_model, messages=[{"role": "user", "content": content}], temperature=0)
    return (resp.choices[0].message.content or "").strip()
