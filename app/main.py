import logging

from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.staticfiles import StaticFiles
from openai import APIError
from pydantic import BaseModel

from app import chat as engine
from app.clients import transcribe
from app.config import ROOT
from app.hospital import get_hospital

log = logging.getLogger(__name__)
STATIC = ROOT / "app" / "static"

app = FastAPI(title="Nile Crescent Medical Group - AI Assistant", version="0.1.0")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/branches")
def branches():
    h = get_hospital()
    return [{"branch_id": b["id"], "name": b["name"], "name_ar": b["name_ar"], "hospital": b["hospital"],
             "address": b["address"], "phone": b["phone"]} for b in h.branches]


@app.get("/specializations")
def specializations(branch: str | None = None):
    h = get_hospital()
    if branch:
        matches = h.find_branches(branch)
        if not matches:
            raise HTTPException(404, f"Unknown branch: {branch}")
        return [h.specialty(sid) for sid in matches[0]["specialization_ids"]]
    return h.specializations


@app.get("/doctors")
def doctors(specialty: str | None = None, branch: str | None = None):
    h = get_hospital()
    sid = bid = None
    if specialty:
        sp = h.find_specialties(specialty)
        if not sp:
            raise HTTPException(404, f"Unknown specialty: {specialty}")
        sid = sp[0]["id"]
    if branch:
        br = h.find_branches(branch)
        if not br:
            raise HTTPException(404, f"Unknown branch: {branch}")
        bid = br[0]["id"]
    return [h.doctor_card(d) for d in h.find_doctors(specialty_id=sid, branch_id=bid)]


@app.post("/transcribe")
async def transcribe_audio(file: UploadFile):
    """Transcribe spoken Arabic or English audio (WAV or MP3) to text."""
    audio = await file.read()
    if not audio:
        raise HTTPException(400, "Empty audio file")
    try:
        text = transcribe(file.filename or "audio.wav", audio)
    except ValueError as exc:
        raise HTTPException(415, str(exc)) from exc
    except APIError as exc:
        log.exception("Transcription provider error")
        raise HTTPException(502, f"The AI provider returned an error: {exc.message}") from exc
    return {"transcribed_text": text}


class ChatRequest(BaseModel):
    message: str
    session_id: str | None = None


@app.post("/chat")
def chat(req: ChatRequest):
    """Send a message. Reuse the returned session_id to continue the conversation.

    `response` is either {"answer": "..."} for medical / conversational replies,
    or {"action": "...", ...} with verified hospital data for action requests.
    """
    if not req.message.strip():
        raise HTTPException(400, "Empty message")
    try:
        session_id, response = engine.chat(req.message.strip(), req.session_id)
    except APIError as exc:
        log.exception("LLM provider error")
        raise HTTPException(502, f"The AI provider returned an error: {exc.message}") from exc
    return {"session_id": session_id, "response": response}


# React UI (built from frontend/ into app/static). Mounted last so API routes take priority.
if (STATIC / "index.html").exists():
    app.mount("/", StaticFiles(directory=STATIC, html=True), name="ui")
