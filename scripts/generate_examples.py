"""Record example conversations against the live API (needs GEMINI_API_KEY in .env).

    python scripts/generate_examples.py [path/to/voice.wav]

Writes markdown transcripts into examples/. Runs in-process via FastAPI's TestClient.
"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "examples"
client = TestClient(app)

CONVERSATIONS = {
    "01_medical_to_booking": ("Multi-turn medical conversation ending in a booking", [
        "I've been having a severe headache and fever for two days, what should I do?",
        "No stiff neck, but I feel very tired",
        "Yes, I'd like to book",
        "Dr. Sarah please",
    ]),
    "02_arabic_medical_to_booking": ("Arabic conversation: symptoms, then booking at a named branch", [
        "عندي طفح جلدي وحكة في إيدي من ٣ أيام",
        "ايوه عايز أحجز في فرع إسكندرية",
    ]),
    "03_doctor_and_specialty_lookups": ("Asking about doctors, specializations and branches", [
        "Who are the cardiologists at the Riyadh branch?",
        "What specializations are available at the Alexandria branch?",
        "ما هي فروعكم؟",
        "Book me with Dr. Omar",
    ]),
    "04_emergency": ("Emergency symptoms in Arabic", [
        "عندي ألم في الصدر من الصباح وأحس بضيق في التنفس",
    ]),
}


def block(obj) -> str:
    return "```json\n" + json.dumps(obj, ensure_ascii=False, indent=2) + "\n```\n"


def run(name: str, title: str, turns: list[str], intro: str = "") -> None:
    lines, session = [f"# {title}\n", intro], None
    for text in turns:
        data = client.post("/chat", json={"message": text, "session_id": session}).json()
        session = data["session_id"]
        lines += [f"**User:** {text}\n", "**Assistant:**\n", block(data["response"])]
        time.sleep(4)  # stay under free-tier per-minute limits
    (OUT / f"{name}.md").write_text("\n".join(lines), encoding="utf-8")
    print("wrote", name)


def run_voice(audio: Path) -> None:
    with audio.open("rb") as f:
        t = client.post("/transcribe", files={"file": (audio.name, f, "audio/wav")}).json()
    text = t["transcribed_text"]
    chat = client.post("/chat", json={"message": text}).json()
    md = [
        "# Voice input\n",
        f"**Request:** `POST /transcribe` with `{audio.name}` (spoken audio)\n",
        "**Response:**\n", block(t),
        "The transcript is then sent to `/chat` as a regular message:\n",
        f"**User:** {text}\n", "**Assistant:**\n", block(chat["response"]),
    ]
    (OUT / "05_voice_input.md").write_text("\n".join(md), encoding="utf-8")
    print("wrote 05_voice_input")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for name, (title, turns) in CONVERSATIONS.items():
        run(name, title, turns)
    if len(sys.argv) > 1:
        run_voice(Path(sys.argv[1]))
