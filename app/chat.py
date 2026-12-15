"""Conversation engine.

Flow per message:
  1. LLM router  -> intent + language + raw mentions (doctor / specialty / branch)
  2a. medical    -> retrieve hospital guidance, LLM writes the answer   -> {"answer": ...}
  2b. action     -> deterministic code resolves mentions against the data -> {"action": ..., ...}
  2c. other      -> short LLM reply                                       -> {"answer": ...}

The LLM never writes an action payload; every doctor, specialty and branch in one comes from the dataset.
"""
import base64
import hashlib
import hmac
import json
import logging
import re
import uuid
import zlib
from dataclasses import asdict, dataclass, field

from app.clients import complete
from app.config import get_settings
from app.hospital import get_hospital
from app.prompts import MEDICAL, ROUTER, SMALLTALK
from app.retrieval import retrieve

log = logging.getLogger(__name__)
HISTORY_TURNS = 12
LANG_NAME = {"ar": "Arabic", "en": "English"}


@dataclass
class Conversation:
    messages: list[dict] = field(default_factory=list)  # {"role": ..., "content": ...}
    specialty_id: str | None = None   # specialty suggested by the last medical answer / lookup
    branch_id: str | None = None
    candidate_ids: list[str] = field(default_factory=list)  # doctors offered in the last list/clarification


_sessions: dict[str, Conversation] = {}  # warm-instance cache; the signed token below is the source of truth


# ---------------------------------------------------------------- stateless sessions
# The session_id handed to the client is "<id>.<signed, compressed conversation state>", so a
# conversation survives restarts and serverless cold starts with no database. The HMAC stops
# clients from forging history; the key is derived from the server's API key.
def _session_key() -> bytes:
    return hashlib.sha256(b"session:" + get_settings().llm_key.encode()).digest()


def _dump(conv: Conversation) -> str:
    conv.messages = conv.messages[-2 * HISTORY_TURNS:]
    raw = zlib.compress(json.dumps(asdict(conv), ensure_ascii=False).encode())
    sig = hmac.new(_session_key(), raw, "sha256").digest()[:16]
    return base64.urlsafe_b64encode(sig + raw).decode().rstrip("=")


def _load(token: str) -> Conversation | None:
    try:
        data = base64.urlsafe_b64decode(token + "=" * (-len(token) % 4))
        sig, raw = data[:16], data[16:]
        if not hmac.compare_digest(sig, hmac.new(_session_key(), raw, "sha256").digest()[:16]):
            return None
        return Conversation(**json.loads(zlib.decompress(raw)))
    except Exception:  # malformed or stale token: start a fresh conversation
        return None


def _restore(session_id: str | None) -> tuple[str, Conversation]:
    sid, _, token = (session_id or "").partition(".")
    if sid and sid in _sessions:
        return sid, _sessions[sid]
    conv = (_load(token) if token else None) or Conversation()
    sid = sid or uuid.uuid4().hex
    _sessions[sid] = conv
    return sid, conv


def _llm(system: str, messages: list[dict], json_mode: bool = False, temperature: float = 0.3) -> str:
    s = get_settings()
    return complete(system, messages, model=s.router_model if json_mode else s.llm_model, temperature=temperature)


def _parse_json(text: str) -> dict:
    """Pull the first JSON object out of a model reply (tolerates ```json fences and extra prose)."""
    m = re.search(r"\{.*\}", text, re.S)
    return json.loads(m.group(0)) if m else {}


# ---------------------------------------------------------------- routing
def route(conv: Conversation) -> dict:
    h = get_hospital()
    try:
        raw = _llm(ROUTER.format(group=h.group["name"]), conv.messages[-HISTORY_TURNS:], json_mode=True, temperature=0)
        r = _parse_json(raw)
    except Exception as exc:
        log.warning("Router failed (%s); treating as medical", exc)
        r = {}
    text = conv.messages[-1]["content"]
    lang = r.get("language") or ("ar" if any("؀" <= c <= "ۿ" for c in text) else "en")
    return {
        "intent": r.get("intent") if r.get("intent") in {
            "medical", "book", "list_doctors", "list_specializations", "list_branches", "other"} else "medical",
        "language": lang if lang in LANG_NAME else "en",
        "doctor": r.get("doctor"), "specialty": r.get("specialty"), "branch": r.get("branch"),
    }


# ---------------------------------------------------------------- handlers
def _t(lang: str, en: str, ar: str) -> str:
    return ar if lang == "ar" else en


def handle_medical(conv: Conversation, lang: str) -> dict:
    h = get_hospital()
    user_turns = [m["content"] for m in conv.messages if m["role"] == "user"][-3:]
    hits = retrieve(" ".join(user_turns))
    if hits:
        conv.specialty_id = hits[0]["specialty_id"]
    guidance = "\n\n".join(
        f"[{e['triage'].upper()}] {e['title']} (specialty: {h.specialty(e['specialty_id'])['name']})\n{e['content']}"
        for e in hits) or "No specific guidance found."
    spec = h.specialty(conv.specialty_id) if conv.specialty_id else None
    branch_hint = f" at our {h.branch(conv.branch_id)['name']} branch" if conv.branch_id else ""
    system = MEDICAL.format(
        group=h.group["name"], group_ar=h.group["name_ar"],
        branches=", ".join(b["name"] for b in h.branches),
        language_name=LANG_NAME[lang],
        specialty=(spec["name_ar"] if lang == "ar" else spec["name"]) if spec else "relevant",
        branch_hint=branch_hint, guidance=guidance,
    )
    return {"answer": _llm(system, conv.messages[-HISTORY_TURNS:]).strip()}


def handle_smalltalk(conv: Conversation, lang: str) -> dict:
    h = get_hospital()
    system = SMALLTALK.format(group=h.group["name"], group_ar=h.group["name_ar"], language_name=LANG_NAME[lang])
    return {"answer": _llm(system, conv.messages[-HISTORY_TURNS:]).strip()}


def _resolve_branch(conv: Conversation, mention: str | None) -> dict | None:
    h = get_hospital()
    if mention:
        found = h.find_branches(mention)
        if found:
            conv.branch_id = found[0]["id"]
            return found[0]
        return None
    return h.branch(conv.branch_id) if conv.branch_id else None


def _resolve_specialty(conv: Conversation, mention: str | None) -> dict | None:
    h = get_hospital()
    if mention:
        found = h.find_specialties(mention)
        if found:
            conv.specialty_id = found[0]["id"]
            return found[0]
        return None
    return h.specialty(conv.specialty_id) if conv.specialty_id else None


def handle_list_branches(conv: Conversation, lang: str, r: dict) -> dict:
    h = get_hospital()
    return {"action": "list_branches", "hospital_group": h.group["name"], "branches": [
        {"branch_id": b["id"], "name": b["name"], "name_ar": b["name_ar"], "country": b["country"],
         "address": b["address"], "phone": b["phone"]} for b in h.branches]}


def handle_list_specializations(conv: Conversation, lang: str, r: dict) -> dict:
    h = get_hospital()
    branch = _resolve_branch(conv, r["branch"])
    if r["branch"] and not branch:
        return _unknown("branch", r["branch"], lang)
    ids = branch["specialization_ids"] if branch else [s["id"] for s in h.specializations]
    out = {"action": "list_specializations"}
    if branch:
        out |= {"branch": branch["name"], "branch_id": branch["id"]}
    out["specializations"] = [h.specialty(i)["name"] for i in ids]
    out["specializations_ar"] = [h.specialty(i)["name_ar"] for i in ids]
    return out


def handle_list_doctors(conv: Conversation, lang: str, r: dict) -> dict:
    h = get_hospital()
    branch = _resolve_branch(conv, r["branch"]) if r["branch"] else None
    if r["branch"] and not branch:
        return _unknown("branch", r["branch"], lang)
    spec = _resolve_specialty(conv, r["specialty"]) if r["specialty"] else None
    if r["specialty"] and not spec:
        return _unknown("specialty", r["specialty"], lang)
    docs = h.find_doctors(specialty_id=spec and spec["id"], branch_id=branch and branch["id"])
    conv.candidate_ids = [d["id"] for d in docs]
    out = {"action": "list_doctors"}
    if spec:
        out |= {"specialty": spec["name"], "specialty_id": spec["id"]}
    if branch:
        out |= {"branch": branch["name"], "branch_id": branch["id"]}
    out["doctors"] = [{"doctor_id": d["id"], "name": d["name"], "name_ar": d["name_ar"],
                       "specialty": h.specialty(d["specialty_id"])["name"],
                       "branch": h.branch(d["branch_id"])["name"]} for d in docs]
    return out


def handle_book(conv: Conversation, lang: str, r: dict) -> dict:
    h = get_hospital()
    branch = _resolve_branch(conv, r["branch"])
    if r["branch"] and not branch:
        return _unknown("branch", r["branch"], lang)
    spec = _resolve_specialty(conv, r["specialty"])
    if r["specialty"] and not spec:
        return _unknown("specialty", r["specialty"], lang)

    sid, bid = spec and spec["id"], branch and branch["id"]
    if r["doctor"]:
        pool = [h.find_doctors(r["doctor"], sid, bid), h.find_doctors(r["doctor"], sid), h.find_doctors(r["doctor"])]
        candidates = next((p for p in pool if p), [])
        if not candidates:
            return _clarify(conv, lang, h.find_doctors(specialty_id=sid, branch_id=bid),
                            _t(lang, f"We have no doctor matching \"{r['doctor']}\". Please choose one of these:",
                               f"لا يوجد لدينا طبيب باسم \"{r['doctor']}\". يرجى الاختيار من الأطباء التالين:"))
    else:
        if conv.candidate_ids and not sid and not bid:
            candidates = [d for d in h.doctors if d["id"] in conv.candidate_ids]
        else:
            candidates = h.find_doctors(specialty_id=sid, branch_id=bid) if (sid or bid) else []
        if not candidates:
            return _clarify(conv, lang, [], _t(
                lang, "Which specialty or doctor would you like to book with?",
                "مع أي تخصص أو طبيب تودّ الحجز؟"))

    if len(candidates) > 1:
        return _clarify(conv, lang, candidates, _t(
            lang, "Several doctors match. Which one would you like to book with?",
            "يوجد أكثر من طبيب مطابق. مع أي طبيب تودّ الحجز؟"))

    d = candidates[0]
    s, b = h.specialty(d["specialty_id"]), h.branch(d["branch_id"])
    conv.specialty_id, conv.branch_id, conv.candidate_ids = s["id"], b["id"], []
    return {
        "action": "book_appointment",
        "doctor_id": d["id"], "doctor_name": d["name"], "doctor_name_ar": d["name_ar"],
        "specialty": s["name"], "specialty_id": s["id"],
        "branch": b["name"], "branch_id": b["id"],
        "hospital": b["hospital"], "hospital_id": h.group["id"],
        "available_days": d["available_days"],
    }


def _clarify(conv: Conversation, lang: str, docs: list[dict], prompt: str) -> dict:
    h = get_hospital()
    conv.candidate_ids = [d["id"] for d in docs]
    return {"action": "select_doctor", "prompt": prompt, "options": [
        {"doctor_id": d["id"], "name": d["name"], "name_ar": d["name_ar"],
         "specialty": h.specialty(d["specialty_id"])["name"], "branch": h.branch(d["branch_id"])["name"]}
        for d in docs]}


def _unknown(kind: str, mention: str, lang: str) -> dict:
    h = get_hospital()
    options = [b["name"] for b in h.branches] if kind == "branch" else [s["name"] for s in h.specializations]
    return {"action": f"unknown_{kind}", "query": mention, "prompt": _t(
        lang, f"We couldn't find the {kind} \"{mention}\". Available options:",
        f"لم نجد \"{mention}\". الخيارات المتاحة:"), "options": options}


ACTIONS = {"book": handle_book, "list_doctors": handle_list_doctors,
           "list_specializations": handle_list_specializations, "list_branches": handle_list_branches}


# ---------------------------------------------------------------- entry point
def chat(message: str, session_id: str | None = None) -> tuple[str, dict]:
    sid, conv = _restore(session_id)
    conv.messages.append({"role": "user", "content": message})
    r = route(conv)
    if r["intent"] in ACTIONS:
        response = ACTIONS[r["intent"]](conv, r["language"], r)
    elif r["intent"] == "other":
        response = handle_smalltalk(conv, r["language"])
    else:
        response = handle_medical(conv, r["language"])
    # keep the assistant turn in history so follow-ups ("yes", "the second one") have context
    conv.messages.append({"role": "assistant",
                          "content": response.get("answer") or json.dumps(response, ensure_ascii=False)})
    return f"{sid}.{_dump(conv)}", response
