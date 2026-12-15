"""Knowledge-base retrieval: bilingual keyword matching, plus embeddings when configured."""
import json
import logging
from functools import lru_cache

import numpy as np

from app.clients import embed
from app.config import DATA_DIR
from app.hospital import normalize

log = logging.getLogger(__name__)
_CACHE = DATA_DIR / "kb_embeddings.json"


@lru_cache
def kb_entries() -> list[dict]:
    return json.loads((DATA_DIR / "medical_kb.json").read_text(encoding="utf-8"))


def _doc_text(e: dict) -> str:
    return f"{e['title']} / {e['title_ar']}. Symptoms: {', '.join(e['keywords'])}. {e['content']}"


@lru_cache
def _kb_matrix() -> np.ndarray | None:
    """Embeddings of every KB entry, computed once and cached to disk."""
    entries = kb_entries()
    ids = [e["id"] for e in entries]
    if _CACHE.exists():
        cached = json.loads(_CACHE.read_text())
        if cached.get("ids") == ids:
            return np.array(cached["vectors"], dtype=np.float32)
    try:
        vectors = embed([_doc_text(e) for e in entries])
    except Exception as exc:  # provider down / quota hit: keyword retrieval still works
        log.warning("Embedding the knowledge base failed, using keywords only: %s", exc)
        return None
    if vectors is None:
        return None
    try:
        _CACHE.write_text(json.dumps({"ids": ids, "vectors": vectors}))
    except OSError:  # read-only filesystem (serverless): keep the vectors in memory only
        pass
    return np.array(vectors, dtype=np.float32)


def _keyword_scores(query: str) -> np.ndarray:
    q = f" {normalize(query)} "
    scores = []
    for e in kb_entries():
        hits = [normalize(k) for k in e["keywords"] if normalize(k) and f" {normalize(k)} " in q]
        # longer phrase matches are more specific; cap so one entry can't dominate
        scores.append(min(1.0, sum(0.35 + 0.1 * len(h.split()) for h in hits)))
    return np.array(scores, dtype=np.float32)


def _embedding_scores(query: str) -> np.ndarray | None:
    matrix = _kb_matrix()
    if matrix is None:
        return None
    try:
        qv = np.array(embed([query])[0], dtype=np.float32)
    except Exception as exc:
        log.warning("Query embedding failed, using keywords only: %s", exc)
        return None
    sims = matrix @ qv / (np.linalg.norm(matrix, axis=1) * np.linalg.norm(qv) + 1e-9)
    return sims


def retrieve(query: str, k: int = 3, min_score: float = 0.3) -> list[dict]:
    """Return up to k relevant KB entries, best first."""
    kw = _keyword_scores(query)
    emb = _embedding_scores(query)
    score = kw if emb is None else 0.6 * emb + 0.4 * kw
    floor = min_score if emb is None else 0.45
    order = np.argsort(-score)
    entries = kb_entries()
    return [entries[i] | {"score": round(float(score[i]), 3)} for i in order[:k] if score[i] >= floor]
