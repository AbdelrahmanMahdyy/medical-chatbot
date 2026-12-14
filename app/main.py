from fastapi import FastAPI, HTTPException, UploadFile

from app.clients import transcribe
from app.hospital import get_hospital

app = FastAPI(title="Nile Crescent Medical Group – AI Assistant", version="0.1.0")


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
    """Transcribe spoken Arabic or English audio to text (Whisper on Groq)."""
    audio = await file.read()
    if not audio:
        raise HTTPException(400, "Empty audio file")
    return {"transcribed_text": transcribe(file.filename or "audio.webm", audio)}


@app.post("/chat")
def chat():
    raise HTTPException(501, "Chat endpoint arrives in step 2.")
