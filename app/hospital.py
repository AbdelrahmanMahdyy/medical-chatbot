"""Hospital group data: loading, lookups and bilingual name matching.

The LLM only extracts raw mentions ("dr omar", "أطفال", "riyadh"); this module
resolves them against the real dataset so structured responses never contain
invented doctors, branches or specialties.
"""
import json
import re
from dataclasses import dataclass
from difflib import SequenceMatcher
from functools import lru_cache

from app.config import DATA_DIR

_AR_DIACRITICS = re.compile(r"[ؗ-ًؚ-ْـ]")
_TITLES = re.compile(r"^(dr|doctor|د|دكتور|الدكتور|دكتوره|الدكتوره)\s+")


def normalize(text: str) -> str:
    """Lowercase, strip Arabic diacritics/tatweel, unify alef/yaa/taa marbuta forms, drop titles."""
    t = _AR_DIACRITICS.sub("", text.strip().lower())
    t = re.sub("[إأآا]", "ا", t).replace("ى", "ي").replace("ة", "ه")
    t = re.sub(r"[^\w\s]", " ", t)
    t = re.sub(r"\s+", " ", t).strip()
    return _TITLES.sub("", t)


def _score(query: str, candidate: str) -> float:
    q, c = normalize(query), normalize(candidate)
    if not q or not c:
        return 0.0
    if q == c:
        return 1.0
    if q in c.split() or all(tok in c.split() for tok in q.split()):
        return 0.9  # e.g. "sarah" -> "sarah hassan"
    if q in c or c in q:
        return 0.8
    return SequenceMatcher(None, q, c).ratio()


@dataclass
class Hospital:
    group: dict
    specializations: list[dict]
    branches: list[dict]
    doctors: list[dict]

    # ---- by id ----
    def specialty(self, sid: str) -> dict:
        return next(s for s in self.specializations if s["id"] == sid)

    def branch(self, bid: str) -> dict:
        return next(b for b in self.branches if b["id"] == bid)

    # ---- fuzzy resolution ----
    def _match(self, mention: str, items: list[dict], fields: list[str], threshold: float) -> list[dict]:
        scored = []
        for it in items:
            names = []
            for f in fields:
                v = it.get(f)
                names.extend(v if isinstance(v, list) else [v] if v else [])
            best = max((_score(mention, n) for n in names), default=0.0)
            if best >= threshold:
                scored.append((best, it))
        if not scored:
            return []
        top = max(s for s, _ in scored)
        return [it for s, it in scored if s >= top - 0.05]

    def find_specialties(self, mention: str) -> list[dict]:
        return self._match(mention, self.specializations, ["name", "name_ar", "aliases"], 0.75)

    def find_branches(self, mention: str) -> list[dict]:
        return self._match(mention, self.branches, ["name", "name_ar", "aliases"], 0.75)

    def find_doctors(self, mention: str | None = None, specialty_id: str | None = None,
                     branch_id: str | None = None) -> list[dict]:
        docs = [d for d in self.doctors
                if (not specialty_id or d["specialty_id"] == specialty_id)
                and (not branch_id or d["branch_id"] == branch_id)]
        if mention:
            docs = self._match(mention, docs, ["name", "name_ar"], 0.7)
        return docs

    # ---- presentation ----
    def doctor_card(self, d: dict) -> dict:
        s, b = self.specialty(d["specialty_id"]), self.branch(d["branch_id"])
        return {
            "doctor_id": d["id"], "name": d["name"], "name_ar": d["name_ar"],
            "specialty": s["name"], "specialty_id": s["id"],
            "branch": b["name"], "branch_id": b["id"],
            "years_experience": d["years_experience"], "available_days": d["available_days"],
        }


@lru_cache
def get_hospital() -> Hospital:
    raw = json.loads((DATA_DIR / "hospital.json").read_text(encoding="utf-8"))
    return Hospital(raw["hospital_group"], raw["specializations"], raw["branches"], raw["doctors"])
